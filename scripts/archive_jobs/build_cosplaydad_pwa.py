#!/usr/bin/env python3
r"""
Builds and packages `c:\P\CosplayDad3D\pwa_public\` for `https://cosplaydad3d.web.app`:
  - Optimizes uploaded field/slicer photos & copies all MakerWorld studio renders
  - Generates PWA icons (`192`, `512`, `apple-touch-icon`) & `1200x630` OpenGraph SMS banner
  - Copies all `.3mf`, `.stl`, and `.scad` files into `pwa_public/files/`
  - Builds 1-click `.zip` bundles (`Warriors_HypeChain_Core_Kit.zip` + `v1`/`v2`/`v4` 51-word packs)
"""

from __future__ import annotations

import json
import shutil
import zipfile
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

REPO_ROOT = Path(r"c:\P\CosplayDad3D")
PUB = REPO_ROOT / "pwa_public"
BRAIN = Path(r"C:\Users\TUFGaming\.gemini\antigravity\brain\b7039b92-340a-48a2-94aa-0c62419da8a1")
UPLOADED = BRAIN / ".user_uploaded"
BAIL_DIR = Path(r"G:\My Drive\!cosplaydad3d\04_MakerWorld_Models\Hype_Chain_Bail")

from batch_generate_hype_chain_words import WORD_CATALOG, VERSION_FOLDER_MAP


def save_web_jpg(src: Path, dst: Path, max_dim: int = 1600, quality: int = 88) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    im = Image.open(src).convert("RGB")
    w, h = im.size
    if max(w, h) > max_dim:
        sc = max_dim / float(max(w, h))
        im = im.resize((int(round(w * sc)), int(round(h * sc))), Image.Resampling.LANCZOS)
    im.save(dst, format="JPEG", quality=quality, optimize=True)


def make_pwa_icons_and_og(img_dir: Path) -> None:
    icons_dir = PUB / "icons"
    icons_dir.mkdir(parents=True, exist_ok=True)

    # App Icon: Deep Navy Stadium Square with Electric Lime Octagon Chain Link + Bold "CD" / "W"
    for sz, fname in [(512, "icon-512.png"), (192, "icon-192.png"), (180, "apple-touch-icon.png")]:
        im = Image.new("RGBA", (sz, sz), (10, 20, 42, 255))
        dr = ImageDraw.Draw(im)
        pad = int(sz * 0.10)
        c = int(sz * 0.14)
        pts_out = [
            (pad + c, pad),
            (sz - pad - c, pad),
            (sz - pad, pad + c),
            (sz - pad, sz - pad - c),
            (sz - pad - c, sz - pad),
            (pad + c, sz - pad),
            (pad, sz - pad - c),
            (pad, pad + c),
        ]
        dr.polygon(pts_out, outline=(68, 214, 22, 255), width=max(6, int(sz * 0.065)))

        try:
            fnt = ImageFont.truetype(r"C:\Windows\Fonts\impact.ttf", int(sz * 0.36))
            fnt_sm = ImageFont.truetype(r"C:\Windows\Fonts\arialbd.ttf", int(sz * 0.095))
        except Exception:
            fnt = ImageFont.load_default()
            fnt_sm = fnt

        dr.text((sz // 2, int(sz * 0.44)), "3D", fill=(68, 214, 22, 255), font=fnt, anchor="mm")
        dr.text((sz // 2, int(sz * 0.72)), "COSPLAYDAD", fill=(235, 242, 255, 255), font=fnt_sm, anchor="mm")
        im.save(icons_dir / fname, format="PNG")

    # OpenGraph 1200x630 SMS / iMessage Preview Card
    og = Image.new("RGB", (1200, 630), (9, 17, 34))
    hero_player = Image.open(img_dir / "hero_warriors_player.jpg").convert("RGB")
    # Fit player photo on left 440x630
    pw, ph = hero_player.size
    sc = max(440.0 / pw, 630.0 / ph)
    hp_res = hero_player.resize((int(pw * sc), int(ph * sc)), Image.Resampling.LANCZOS)
    ox = (hp_res.width - 440) // 2
    oy = max(0, (hp_res.height - 630) // 4)
    og.paste(hp_res.crop((ox, oy, ox + 440, oy + 630)), (0, 0))

    # Paste trio render on right bottom
    trio = Image.open(img_dir / "render_v1_beast_mvp_legend.jpg").convert("RGB")
    tw, th = trio.size
    tsc = min(700.0 / tw, 360.0 / th)
    trio_res = trio.resize((int(tw * tsc), int(th * tsc)), Image.Resampling.LANCZOS)
    og.paste(trio_res, (470 + (700 - trio_res.width) // 2, 255))

    dr = ImageDraw.Draw(og)
    try:
        f1 = ImageFont.truetype(r"C:\Windows\Fonts\impact.ttf", 58)
        f2 = ImageFont.truetype(r"C:\Windows\Fonts\arialbd.ttf", 27)
        f3 = ImageFont.truetype(r"C:\Windows\Fonts\arialbd.ttf", 22)
    except Exception:
        f1 = f2 = f3 = ImageFont.load_default()

    dr.text((475, 42), "@COSPLAYDAD3D", fill=(68, 214, 22), font=f3)
    dr.text((475, 78), "WARRIORS HYPE CHAIN", fill=(255, 255, 255), font=f1)
    dr.text((475, 146), "3D PRINT FILE VAULT (.3MF + .STL)", fill=(168, 192, 228), font=f2)
    dr.text((475, 192), "Pendants • 3-Ring Connectors • 153 Pre-Made Word Links", fill=(68, 214, 22), font=f3)
    og.save(img_dir / "og_share_banner.jpg", format="JPEG", quality=90, optimize=True)


def main() -> None:
    PUB.mkdir(parents=True, exist_ok=True)
    img_dir = PUB / "images"
    files_dir = PUB / "files"
    img_dir.mkdir(parents=True, exist_ok=True)
    files_dir.mkdir(parents=True, exist_ok=True)

    # 1. Stage Photos & MakerWorld Renders
    img_map = [
        (UPLOADED / "media_1795733462118_7fc94cf6.jpg", img_dir / "hero_warriors_player.jpg", 1400),
        (UPLOADED / "media_1795733527089_ff7a0659.jpg", img_dir / "green_bail_3view.jpg", 1400),
        (UPLOADED / "media_1795733961311_45b7c8a9.jpg", img_dir / "slicer_w_pendant.jpg", 1400),
        (UPLOADED / "media_1795733983436_c49245f2.jpg", img_dir / "slicer_warriors_pendant.jpg", 1400),
        (BAIL_DIR / "MakerWorld_Renders" / "01_Compare_v1_v2_v4_MVP_2Color.png", img_dir / "render_compare_mvp.jpg", 1800),
        (BAIL_DIR / "MakerWorld_Renders" / "02_v1_BEAST_MVP_LEGEND_Showcase_2Color.png", img_dir / "render_v1_beast_mvp_legend.jpg", 1800),
        (BAIL_DIR / "MakerWorld_Renders" / "03_v1_MVP_Solo_2Color.png", img_dir / "render_v1_mvp_solo.jpg", 1400),
        (BAIL_DIR / "MakerWorld_Renders" / "04_v2_MVP_Solo_2Color.png", img_dir / "render_v2_mvp_solo.jpg", 1400),
        (BAIL_DIR / "MakerWorld_Renders" / "05_v4_MVP_Solo_2Color.png", img_dir / "render_v4_mvp_solo.jpg", 1400),
        (BAIL_DIR / "MakerWorld_Renders" / "07_Pendant_Connectors_v1_v2_v4_Preview.png", img_dir / "pendant_connectors_preview.jpg", 1600),
        (BAIL_DIR / "MakerWorld_Renders" / "08_Assembled_3Ring_And_MiniLink_Fit.png", img_dir / "assembled_connectors_fit.jpg", 1600),
        (BAIL_DIR / "MakerWorld_Renders" / "09_TwoTone_CHAMP_InnerAccent_Showcase.png", img_dir / "render_champ_twotone.jpg", 1800),
        (BAIL_DIR / "v1_Curved_Stadium_Link" / "v1_Curved_Stadium_Preview.png", img_dir / "preview_v1_hustle.jpg", 1500),
        (BAIL_DIR / "v2_Octagon_Curved_Text_Section" / "v2_Octagon_Curved_Text_Preview.png", img_dir / "preview_v2_hustle.jpg", 1500),
        (BAIL_DIR / "v4_Octagon_Flush_Chamfered_Text" / "v4_Octagon_Flush_Chamfered_Preview.png", img_dir / "preview_v4_hustle.jpg", 1500),
        (BAIL_DIR / "03_WARRIORS_Pendant_Repaired_Front.png", img_dir / "repaired_warriors_front.jpg", 1400),
        (BAIL_DIR / "05_Letter_W_Pendant_Repaired_Front.png", img_dir / "repaired_w_front.jpg", 1400),
        (BAIL_DIR / "08_HypeChain_Plain_Link_Preview.png", img_dir / "plain_link_preview.jpg", 1400),
    ]
    for src, dst, mdim in img_map:
        save_web_jpg(src, dst, max_dim=mdim)

    make_pwa_icons_and_og(img_dir)

    # Ensure NO .scad source files are ever staged or shipped on the public website
    shutil.rmtree(files_dir / "scad", ignore_errors=True)

    # 2. Stage Core Pendants (True CAD Multi-Part .3MFs!), Connectors, Bails, and Plain Link
    core_copies = [
        (BAIL_DIR / "WARRIORS_Pendant_And_Bail_MultiColor.3mf", files_dir / "pendants" / "WARRIORS_Pendant_And_Bail_MultiColor.3mf"),
        (BAIL_DIR / "Letter_W_Pendant_And_Bail_MultiColor.3mf", files_dir / "pendants" / "Letter_W_Pendant_And_Bail_MultiColor.3mf"),
        (BAIL_DIR / "WARRIORS_HypeChain_Pendant_Repaired_v1.stl", files_dir / "pendants" / "WARRIORS_HypeChain_Pendant_Repaired_v1.stl"),
        (BAIL_DIR / "Letter_W_Axe_HypeChain_Repaired_v1.stl", files_dir / "pendants" / "Letter_W_Axe_HypeChain_Repaired_v1.stl"),
        (BAIL_DIR / "HypeChain_Green_Bail_PinchLock_v1.stl", files_dir / "bail" / "HypeChain_Green_Bail_PinchLock_v1.stl"),
        (BAIL_DIR / "HypeChain_Green_Bail_SolidClosed_v1.stl", files_dir / "bail" / "HypeChain_Green_Bail_SolidClosed_v1.stl"),
        (BAIL_DIR / "Pendant_Top_Loop_Tab_v1.stl", files_dir / "bail" / "Pendant_Top_Loop_Tab_v1.stl"),
        (BAIL_DIR / "HypeChain_v1_Connector_Set.3mf", files_dir / "connectors" / "HypeChain_v1_Connector_Set.3mf"),
        (BAIL_DIR / "HypeChain_v1_3Ring_Connector.stl", files_dir / "connectors" / "HypeChain_v1_3Ring_Connector.stl"),
        (BAIL_DIR / "HypeChain_v1_Mini_Pendant_Link.stl", files_dir / "connectors" / "HypeChain_v1_Mini_Pendant_Link.stl"),
        (BAIL_DIR / "HypeChain_v2_Connector_Set.3mf", files_dir / "connectors" / "HypeChain_v2_Connector_Set.3mf"),
        (BAIL_DIR / "HypeChain_v2_3Ring_Connector.stl", files_dir / "connectors" / "HypeChain_v2_3Ring_Connector.stl"),
        (BAIL_DIR / "HypeChain_v2_Mini_Pendant_Link.stl", files_dir / "connectors" / "HypeChain_v2_Mini_Pendant_Link.stl"),
        (BAIL_DIR / "HypeChain_v4_Connector_Set.3mf", files_dir / "connectors" / "HypeChain_v4_Connector_Set.3mf"),
        (BAIL_DIR / "HypeChain_v4_3Ring_Connector.stl", files_dir / "connectors" / "HypeChain_v4_3Ring_Connector.stl"),
        (BAIL_DIR / "HypeChain_v4_Mini_Pendant_Link.stl", files_dir / "connectors" / "HypeChain_v4_Mini_Pendant_Link.stl"),
        (BAIL_DIR / "HypeChain_Plain_Link_v1.stl", files_dir / "links" / "HypeChain_Plain_Link_v1.stl"),
    ]
    for src, dst in core_copies:
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)

    # 3. Copy all 153 Pre-Made Word `.stl` Files + Build Per-Version `.zip` Packs
    zips_dir = files_dir / "zips"
    zips_dir.mkdir(parents=True, exist_ok=True)

    catalog_json = []
    for cat_folder, slug, disp in WORD_CATALOG:
        cat_label = {
            "00_Plain_Matching_Link": "Plain Matching",
            "01_Sports_Hype_And_Dugout": "Sports & Dugout",
            "02_Youth_And_Pro_Mascots": "Team Mascots",
            "03_Pro_Fanbase_Favorites": "Pro Fanbases",
            "04_Family_Coaches_And_Kids": "Coaches, Family & Kids",
        }.get(cat_folder, "Words")
        catalog_json.append(
            {
                "slug": slug,
                "label": disp if disp else "PLAIN (No Text)",
                "category": cat_label,
                "has_3mf": bool(disp),
            }
        )

    for ver, v_folder in VERSION_FOLDER_MAP.items():
        ver_word_out = files_dir / "words" / ver
        ver_3mf_out = files_dir / "words_3mf" / ver
        ver_word_out.mkdir(parents=True, exist_ok=True)
        ver_3mf_out.mkdir(parents=True, exist_ok=True)

        zip_p = zips_dir / f"HypeChain_{ver}_All_51_Links.zip"
        with zipfile.ZipFile(zip_p, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
            for c_fn in [f"HypeChain_{ver}_Connector_Set.3mf", f"HypeChain_{ver}_3Ring_Connector.stl", f"HypeChain_{ver}_Mini_Pendant_Link.stl"]:
                zf.write(files_dir / "connectors" / c_fn, arcname=f"00_Pendant_Connectors/{c_fn}")
            for cat_folder, slug, _ in WORD_CATALOG:
                src_stl = BAIL_DIR / v_folder / "PreMade_STLs" / cat_folder / f"HypeChain_{ver}_{slug}.stl"
                dst_stl = ver_word_out / f"HypeChain_{ver}_{slug}.stl"
                shutil.copy2(src_stl, dst_stl)
                zf.write(src_stl, arcname=f"{cat_folder}/{src_stl.name}")

        zip_3mf = zips_dir / f"HypeChain_{ver}_All_50_2Color_3MFs.zip"
        with zipfile.ZipFile(zip_3mf, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as z3:
            z3.write(files_dir / "connectors" / f"HypeChain_{ver}_Connector_Set.3mf", arcname=f"00_Pendant_Connectors/HypeChain_{ver}_Connector_Set.3mf")
            for cat_folder, slug, disp in WORD_CATALOG:
                if not disp:
                    continue
                src_3mf = BAIL_DIR / v_folder / "PreMade_2Color_3MFs" / cat_folder / f"HypeChain_{ver}_{slug}_2Color.3mf"
                dst_3mf = ver_3mf_out / src_3mf.name
                if src_3mf.exists():
                    shutil.copy2(src_3mf, dst_3mf)
                    z3.write(src_3mf, arcname=f"{cat_folder}/{src_3mf.name}")

    # 4. Build 1-Click `Warriors_HypeChain_Complete_Starter_Kit.zip`
    starter_zip = zips_dir / "Warriors_HypeChain_Complete_Starter_Kit.zip"
    with zipfile.ZipFile(starter_zip, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for _, dst in core_copies:
            zf.write(dst, arcname=f"{dst.parent.name}/{dst.name}")
        for ver in ["v1", "v2", "v4"]:
            for slug in ["PLAIN_NoText", "WARRIORS", "HUSTLE", "MVP", "HOME_RUN", "BEAST", "LEGEND", "GOAT", "COACH"]:
                p_w = files_dir / "words" / ver / f"HypeChain_{ver}_{slug}.stl"
                if p_w.exists():
                    zf.write(p_w, arcname=f"starter_word_links_stl/{ver}/{p_w.name}")
                p_3 = files_dir / "words_3mf" / ver / f"HypeChain_{ver}_{slug}_2Color.3mf"
                if p_3.exists():
                    zf.write(p_3, arcname=f"starter_word_links_2color_3mf/{ver}/{p_3.name}")

    (PUB / "catalog.json").write_text(json.dumps(catalog_json, indent=2), encoding="utf-8")

    total_mb = sum(f.stat().st_size for f in PUB.rglob("*") if f.is_file()) / (1024 * 1024)
    print(f"[PWA Build] Staged complete PWA in {PUB} ({total_mb:.1f} MB total)")
    for zp in sorted(zips_dir.glob("*.zip")):
        print(f"  - {zp.name}: {zp.stat().st_size / (1024*1024):.1f} MB")


if __name__ == "__main__":
    main()
