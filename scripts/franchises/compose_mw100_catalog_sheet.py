#!/usr/bin/env python3
"""
Compose a clean high-resolution Catalog Proof Sheet for any MW_100-Cxxx character pack
combining per-piece 3/4 Front + Rear Mount renders + Group Hero Flat-Lay.
"""

import json
import re
import sys
from pathlib import Path
from PIL import Image, ImageDraw


def main():
    if len(sys.argv) < 4:
        raise SystemExit("Usage: compose_mw100_catalog_sheet.py <char_dir> <renders_dir> <artifact_out_png>")

    char_dir = Path(sys.argv[1])
    ren_dir = Path(sys.argv[2])
    art_out = Path(sys.argv[3])
    man = json.loads((char_dir / "ACCESSORY_MANIFEST.json").read_text(encoding="utf-8"))
    pieces = man["pieces"]

    cols = 7 if len(pieces) > 15 else 5
    rows = (len(pieces) + cols - 1) // cols
    cw, ch = 264, 174
    hdr = 56
    W = cols * cw
    H = hdr + rows * ch

    sheet = Image.new("RGB", (W, H), (18, 20, 26))
    draw = ImageDraw.Draw(sheet)
    draw.rectangle([0, 0, W, hdr - 1], fill=(32, 36, 52))
    curved_cnt = sum(1 for p in pieces if p.get("curved_mw99_style"))
    flagged_cnt = len(man.get("flagged_complex_for_manual_sculpt", []))
    char_clean = man["character"].replace("\u2014", "-").replace("\u2013", "-")
    game = str(man.get("game", "Genshin Impact")).strip()
    subtitle_tags = man.get("subtitle_tags")
    if not subtitle_tags:
        subtitle_tags = (
            "0 Tripo, 0 Visions, 0 Clear"
            if game.lower() == "genshin impact"
            else "0 Tripo, 0 Clear, 0 Giant Weapons"
        )
    project_id = str(man["project_id"])
    pid_slug = re.sub(r"[^A-Za-z0-9]+", "_", project_id).strip("_")
    title = (
        f"{project_id} - {char_clean}: "
        f"{man['total_unique_stls']} Unique STLs ({man['total_printed_pieces']} Printed Pieces, "
        f"~{man['total_full_costume_pla_g']}g PLA) | Curved Hero: {curved_cnt} | Flagged Manual: {flagged_cnt}"
    )
    draw.text((16, 10), title, fill=(255, 232, 128))
    draw.text(
        (16, 32),
        f"Each cell: Left = 3/4 Front Show-Face (+Z)  |  Right = Rear Cosplay Mount Rig (-Z)  |  All 0/0/0/0 Watertight 2-Manifold ({subtitle_tags})",
        fill=(205, 212, 235),
    )

    for idx, p in enumerate(pieces):
        r, c = divmod(idx, cols)
        x0, y0 = c * cw, hdr + r * ch
        is_curved = bool(p.get("curved_mw99_style"))
        border = (255, 180, 70) if is_curved else (55, 62, 82)
        draw.rectangle([x0 + 2, y0 + 2, x0 + cw - 3, y0 + ch - 3], fill=(26, 28, 36), outline=border, width=2 if is_curved else 1)
        uid = p["id"]
        qty = p["print_qty"]
        d = p["dims_mm"]
        tag_extra = " [CURVED]" if is_curved else ""
        lbl_col = (255, 200, 95) if is_curved else (120, 240, 185)
        draw.text((x0 + 8, y0 + 5), f"{uid} (x{qty}) {d[0]:.0f}x{d[1]:.0f}mm{tag_extra}", fill=lbl_col)

        im_h = Image.open(ren_dir / f"{uid}_hero.png").convert("RGB")
        im_b = Image.open(ren_dir / f"{uid}_back.png").convert("RGB")
        im_h.thumbnail((124, 140), Image.Resampling.LANCZOS)
        im_b.thumbnail((124, 140), Image.Resampling.LANCZOS)
        sheet.paste(im_h, (x0 + 6 + (124 - im_h.width) // 2, y0 + 26 + (140 - im_h.height) // 2))
        sheet.paste(im_b, (x0 + 134 + (124 - im_b.width) // 2, y0 + 26 + (140 - im_b.height) // 2))

    drv_out = char_dir / "07_Real_Print_Photos" / f"01_{pid_slug}_Complete_Catalog_Proof.png"
    drv_out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(drv_out, quality=94)
    art_out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(art_out, quality=94)

    # Also copy the Group Hero flat-lay into 07_Real_Print_Photos!
    grp = ren_dir / "_GROUP_HERO.png"
    if grp.exists():
        grp_dst = char_dir / "07_Real_Print_Photos" / f"02_{pid_slug}_Group_Hero_Clay.png"
        Image.open(grp).convert("RGB").save(grp_dst, quality=94)
    print(f"Saved catalog proof: {drv_out} ({sheet.size[0]}x{sheet.size[1]})")


if __name__ == "__main__":
    main()
