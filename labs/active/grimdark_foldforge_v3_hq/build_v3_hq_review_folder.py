#!/usr/bin/env python3
"""
Build the clean flat Review Folder (`00_REVIEW_V3_HQ_FIXED_4_HEROES`) with:
  - 8 numbered `.jpg` images (Slicer-Truth 2x2 + Before-vs-After comparison for E03, V2_02, E09, E12)
  - 4 verified support-unlockable `.3mf` files right inside `Print_Ready_3MFs/`
  - Exact XML bed-gap + zero per-object `enable_support` lock verification
"""
import json
import math
import shutil
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

GD = Path(r"G:\My Drive\!cosplaydad3d\Grim Dark")
HQ_ROOT = GD / "16_Cycle7_FoldForge_v3_HQ_4Hero_Rebuild"
TMF_DIR = HQ_ROOT / "00_Print_Ready_3MFs"
OUT = GD / "00_REVIEW_V3_HQ_FIXED_4_HEROES"
OUT_3MF = OUT / "Print_Ready_3MFs"
OUT.mkdir(parents=True, exist_ok=True)
OUT_3MF.mkdir(parents=True, exist_ok=True)

OLD_IMAGES = {
    "E03": GD / "15_Cycle6_Expo_FoldForge_12_Collection" / "e03_reliquary_gatehouse" / "c6" / "01_hero_34.png",
    "V2_02": GD / "13_Cycle5_FoldForge_v2_BattleForged_Table" / "v2_02_cathedral_transept_accordion" / "r3" / "01_hero_34.png",
    "E09": GD / "15_Cycle6_Expo_FoldForge_12_Collection" / "e09_siege_gatehouse_bastion" / "c5" / "01_hero_34.png",
    "E12": GD / "15_Cycle6_Expo_FoldForge_12_Collection" / "e12_shrine_obelisk_cloister" / "c5" / "01_hero_34.png",
}

NS = {
    "m": "http://schemas.microsoft.com/3dmanufacturing/core/2015/02",
    "p": "http://schemas.microsoft.com/3dmanufacturing/production/2015/06",
}


def verify_3mf_xml(p: Path):
    with zipfile.ZipFile(p, "r") as zf:
        ps = json.loads(zf.read("Metadata/project_settings.config").decode("utf-8"))
        ms_raw = zf.read("Metadata/model_settings.config").decode("utf-8")
        ms_xml = ET.fromstring(ms_raw)
        root_model = ET.fromstring(zf.read("3D/3dmodel.model"))
        obj_support_locked = 'key="enable_support"' in ms_raw

        obj_bounds = {}
        for obj in root_model.findall(".//m:resources/m:object", NS):
            oid = obj.attrib["id"]
            comp = obj.find(".//m:components/m:component", NS)
            if comp is not None:
                cpath = comp.attrib.get("{http://schemas.microsoft.com/3dmanufacturing/production/2015/06}path", "").lstrip("/")
                sub = ET.fromstring(zf.read(cpath))
                vs = [[float(v.attrib["x"]), float(v.attrib["y"]), float(v.attrib["z"])] for v in sub.findall(".//m:vertex", NS)]
                arr = np.array(vs)
                obj_bounds[oid] = (arr.min(axis=0), arr.max(axis=0))

        item_tf = {}
        for item in root_model.findall(".//m:build/m:item", NS):
            t = [float(x) for x in item.attrib["transform"].split()]
            item_tf[item.attrib["objectid"]] = (t[9], t[10], t[11])

        boxes = []
        oob = 0
        max_z0 = 0.0
        min_mgn = 999.0
        for oid, (bmin, bmax) in obj_bounds.items():
            tx, ty, tz = item_tf[oid]
            x0, x1 = float(bmin[0] + tx), float(bmax[0] + tx)
            y0, y1 = float(bmin[1] + ty), float(bmax[1] + ty)
            z0 = float(bmin[2] + tz)
            max_z0 = max(max_z0, abs(z0))
            mgn = min(x0, 256.0 - x1, y0, 256.0 - y1)
            min_mgn = min(min_mgn, mgn)
            if mgn < 0.0:
                oob += 1
            boxes.append((x0, x1, y0, y1))

        overlaps = 0
        min_gap = 999.0
        for i in range(len(boxes)):
            for j in range(i + 1, len(boxes)):
                ax0, ax1, ay0, ay1 = boxes[i]
                bx0, bx1, by0, by1 = boxes[j]
                gx = max(0.0, max(ax0 - bx1, bx0 - ax1))
                gy = max(0.0, max(ay0 - by1, by0 - ay1))
                if gx == 0.0 and gy == 0.0:
                    overlaps += 1
                else:
                    min_gap = min(min_gap, math.hypot(gx, gy) if (gx > 0 and gy > 0) else max(gx, gy))
        return {
            "overlaps": overlaps, "oob": oob, "min_gap": round(min_gap, 2),
            "min_mgn": round(min_mgn, 2), "max_z0": round(max_z0, 3),
            "obj_support_locked": obj_support_locked,
            "global_sup": ps.get("enable_support"),
            "walls": ps.get("wall_loops"), "infill": ps.get("sparse_infill_density"),
            "precise": ps.get("precise_outer_wall"),
        }


def make_before_after(title: str, old_p: Path, new_hero_p: Path, new_macro_p: Path, dst: Path):
    h = 840
    imgs = []
    for p in (old_p, new_hero_p, new_macro_p):
        im = Image.open(p).convert("RGB")
        imgs.append(im.resize((int(im.width * h / im.height), h), Image.Resampling.LANCZOS))
    pad, hdr, bar = 16, 56, 34
    W = pad * 4 + sum(im.width for im in imgs)
    H = hdr + bar + h + pad * 2
    canvas = Image.new("RGB", (W, H), (20, 22, 28))
    draw = ImageDraw.Draw(canvas)
    try:
        f_hdr = ImageFont.truetype("consolab.ttf", 24)
        f_bar = ImageFont.truetype("consola.ttf", 17)
    except Exception:
        f_hdr = f_bar = ImageFont.load_default()
    draw.text((pad, 14), title, fill=(248, 225, 150), font=f_hdr)
    labels = ["BEFORE (OLD VERSION)", "AFTER: NEW V3 HQ (FLAT SLICER VIEW)", "AFTER: 3.0x EXTREME MACRO"]
    cx = pad
    for lbl, im in zip(labels, imgs):
        draw.rectangle([cx, hdr, cx + im.width, hdr + bar], fill=(34, 38, 48))
        draw.text((cx + 10, hdr + 7), lbl, fill=(235, 240, 250), font=f_bar)
        canvas.paste(im, (cx, hdr + bar))
        cx += im.width + pad
    canvas.save(dst, "JPEG", quality=93)


def main():
    man = json.loads((TMF_DIR / "v3_hq_3mf_manifest.json").read_text(encoding="utf-8"))
    print("=== V3 HQ XML VERIFICATION & REVIEW FOLDER BUILD ===")
    for idx, item in enumerate(man["kits"], 1):
        kid = item["kit_id"]
        slug = item["slug"]
        cyc = item["cycle"]
        cdir = HQ_ROOT / slug / cyc
        tmf_p = Path(item["tmf"])
        xml_r = verify_3mf_xml(tmf_p)
        print(
            f"  [{kid:5s} {cyc}] ov={xml_r['overlaps']} oob={xml_r['oob']} gap={xml_r['min_gap']:5.2f}mm "
            f"mgn={xml_r['min_mgn']:5.2f}mm z0={xml_r['max_z0']:.3f} | obj_sup_lock={xml_r['obj_support_locked']} "
            f"global_sup={xml_r['global_sup']} {xml_r['walls']}w/{xml_r['infill']} pow={xml_r['precise']}"
        )
        assert xml_r["overlaps"] == 0 and xml_r["oob"] == 0 and not xml_r["obj_support_locked"]

        # Copy Slicer-Truth 2x2 + compose Before-vs-After
        st_src = Path(item["slicer_truth_sheet"])
        shutil.copy2(st_src, OUT / f"{idx:02d}_{kid}_A_Slicer_Truth_2x2.jpg")
        make_before_after(
            f"{kid} — {item['title']} ({cyc.upper()}) | BEFORE vs. NEW V3 HQ",
            OLD_IMAGES[kid],
            cdir / "st_01_slicer_hero.png",
            cdir / "st_02_slicer_macro_3x.png",
            OUT / f"{idx:02d}_{kid}_B_BEFORE_vs_AFTER.jpg",
        )
        shutil.copy2(tmf_p, OUT_3MF / tmf_p.name)

    print(f"Created {len(list(OUT.glob('*.jpg')))} JPEGs in {OUT} + {len(list(OUT_3MF.glob('*.3mf')))} .3mf files in {OUT_3MF}")


if __name__ == "__main__":
    main()
