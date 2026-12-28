#!/usr/bin/env python3
"""
Phase 1 Research & Visual Reference Harvester (`labs/active/canforge_upcycled_terrain/fetch_references.py`)
===========================================================================================================
Pulls verified, publicly accessible reference examples of:
  1. Existing upcycled soda-can / Pringles-can / industrial modular tabletop terrain:
     - `miniforall.com` (public creator showcase for Soda Can Industrial Towers & Chip Tower Terrain)
     - GitHub `medicationforall/cqterrain` (open-source CadQuery walkway, bridge, pipe, ladder, greeble docs)
  2. Real-world heavy industrial architecture references:
     - Wikimedia Commons (using polite `iiurlwidth=1200` thumbnails + 1.1s pacing)
     - Verified existing studio Wikimedia industrial photos (Landschaftspark Duisburg Blast Furnaces, Zeche Zollverein)

Saves all images ONLY on Google Drive under:
  G:\\My Drive\\!cosplaydad3d\\Grim Dark\\19_CanForge_Upcycled_Terrain_Suite\\01_Reference_Research\\
"""

from __future__ import annotations

import json
import re
import shutil
import time
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional

from PIL import Image

from cosplaydad.cad.sheets import compose_grid_sheet, open_rgb
from cosplaydad.config import find_drive_root

UA = "CosplayDad3D-CanForgeResearch/1.0 (https://cosplaydad3d.web.app; tabletop terrain research)"


def get_suite_root() -> Path:
    root = find_drive_root() / "Grim Dark" / "19_CanForge_Upcycled_Terrain_Suite"
    root.mkdir(parents=True, exist_ok=True)
    return root


def fetch_text(url: str, timeout: int = 18) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8", errors="replace")


def fetch_json(url: str, timeout: int = 18) -> Any:
    return json.loads(fetch_text(url, timeout=timeout))


def safe_slug(text: str, max_len: int = 42) -> str:
    s = re.sub(r"[^A-Za-z0-9]+", "_", text).strip("_")
    return (s[:max_len] or "ref").strip("_")


def download_image(url: str, dst: Path, min_side: int = 260, timeout: int = 22) -> Optional[Dict[str, Any]]:
    try:
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read()
        if len(raw) < 6000:
            return None
        tmp = dst.with_suffix(".tmp")
        tmp.write_bytes(raw)
        try:
            with Image.open(tmp) as im:
                im.load()
                w, h = im.size
                if min(w, h) < min_side:
                    return None
                rgb = im.convert("RGB")
                if max(w, h) > 1600:
                    rgb.thumbnail((1600, 1600), Image.Resampling.LANCZOS)
                rgb.save(dst, "JPEG", quality=90)
                fw, fh = rgb.size
        finally:
            tmp.unlink(missing_ok=True)
        return {"path": str(dst), "width": fw, "height": fh, "source_url": url}
    except Exception as exc:
        print(f"    [skip] {url[:75]} -> {exc}")
        return None


def harvest_miniforall_site(out_dir: Path) -> List[Dict[str, Any]]:
    print("\n=== 1. miniforall.com (Soda Can Tower & Chip Tower Creator Site) ===")
    results: List[Dict[str, Any]] = []
    seen_imgs = set()
    try:
        home = fetch_text("https://miniforall.com/")
    except Exception as e:
        print("  miniforall.com err:", e)
        return results

    hrefs = re.findall(r'href=["\']([^"\']+)["\']', home, flags=re.IGNORECASE)
    cand_pages = [
        "https://miniforall.com/cantower",
        "https://miniforall.com/cantowerlarge",
        "https://miniforall.com/chiptower",
        "https://miniforall.com/chiptowerdouble",
        "https://miniforall.com/gothictower",
        "https://miniforall.com/pipeterrain",
        "https://miniforall.com/terrainkits",
        "https://miniforall.com/",
    ]
    print(f"  Targeted {len(cand_pages)} miniforall pages")

    idx = 0
    for page_url in cand_pages:
        try:
            html = home if page_url == "https://miniforall.com/" else fetch_text(page_url)
        except Exception:
            continue
        # Match both standard image extensions and CDN/GitHub user-attachments / googleusercontent img src URLs
        imgs = re.findall(r'<img[^>]+src=["\']([^"\']+)["\']', html, flags=re.IGNORECASE)
        imgs += re.findall(r'https?://[^"\'\s>]+?\.(?:jpg|jpeg|png|webp)', html, flags=re.IGNORECASE)
        page_got = 0
        for img_src in imgs:
            full_img = urllib.parse.urljoin(page_url, img_src)
            if full_img in seen_imgs:
                continue
            if any(skip in full_img.lower() for skip in ["logo", "icon", "avatar", "favicon", "gravatar", "badge", ".svg", "data:image"]):
                continue
            seen_imgs.add(full_img)
            page_slug = Path(urllib.parse.urlparse(page_url).path).stem or "home"
            fname = f"MF_{idx + 1:02d}_{safe_slug(page_slug + '_' + str(page_got + 1))}.jpg"
            info = download_image(full_img, out_dir / fname, min_side=360)
            if info:
                idx += 1
                info.update({
                    "category": "existing_can_terrain",
                    "source": f"miniforall.com/{page_slug}",
                    "title": f"miniforall {page_slug} #{page_got + 1}",
                    "page_url": page_url,
                })
                results.append(info)
                page_got += 1
                print(f"    [OK] {fname} ({info['width']}x{info['height']})")
            if page_got >= 2:
                break
        if len(results) >= 12:
            break
    return results


def harvest_cqterrain_github(out_dir: Path) -> List[Dict[str, Any]]:
    print("\n=== 2. GitHub medicationforall/cqterrain (Curated Modular Industrial Parts) ===")
    results: List[Dict[str, Any]] = []
    try:
        tree = fetch_json("https://api.github.com/repos/medicationforall/cqterrain/git/trees/main?recursive=1")
    except Exception as e:
        print("  GitHub err:", e)
        return results

    all_imgs = [
        it["path"]
        for it in tree.get("tree", [])
        if it.get("type") == "blob" and it["path"].lower().endswith((".png", ".jpg", ".jpeg"))
    ]
    dirs = sorted({"/".join(p.split("/")[:3]) for p in all_imgs if p.startswith("documentation/image/")})
    print("  cqterrain doc categories:", dirs)

    # Pick representative hero images across the key structural categories matching can/tube upcycling
    picks = [
        ("walkway", ["documentation/image/walkway/01.png", "documentation/image/walkway/05.png"]),
        ("bridge", ["documentation/image/bridge/01.png", "documentation/image/bridge/06.png"]),
        ("pipe", ["documentation/image/pipe/01.png", "documentation/image/pipe/25.png", "documentation/image/pipe/31.png"]),
        ("ladder", ["documentation/image/ladder/02_rendered.png", "documentation/image/ladder/03_rendered.png"]),
        ("greeble", ["documentation/image/greeble/04.png", "documentation/image/greeble/10.png"]),
    ]
    # Also grab any silo / tower / industrial / platform / barrier images if present
    extra_cats = [d for d in dirs if any(k in d.lower() for k in ["tower", "silo", "platform", "industrial", "can", "bunker", "door", "window", "support", "stair"])]
    for ec in extra_cats[:5]:
        matches = [p for p in all_imgs if p.startswith(ec + "/")]
        if matches:
            picks.append((ec.split("/")[-1], [matches[-1]]))

    idx = 0
    for cat_name, rel_paths in picks:
        for rp in rel_paths:
            if rp not in all_imgs:
                continue
            raw_url = f"https://raw.githubusercontent.com/medicationforall/cqterrain/main/{urllib.parse.quote(rp)}"
            idx += 1
            fname = f"CQ_{idx:02d}_{safe_slug(cat_name + '_' + Path(rp).stem)}.jpg"
            info = download_image(raw_url, out_dir / fname, min_side=240)
            if info:
                info.update({
                    "category": "existing_can_terrain",
                    "source": "GitHub medicationforall/cqterrain",
                    "title": f"cqterrain {cat_name}: {Path(rp).stem}",
                    "repo_url": "https://github.com/medicationforall/cqterrain",
                })
                results.append(info)
                print(f"    [OK] {fname} ({info['width']}x{info['height']})")
    return results


def harvest_wikimedia_industrial(out_dir: Path) -> List[Dict[str, Any]]:
    print("\n=== 3. Real-World Heavy Industrial Architecture (Wikimedia + Verified Studio Refs) ===")
    results: List[Dict[str, Any]] = []

    # First copy the 3 verified heavy-industrial blast furnace / refinery photos already curated in Grim Dark ref lib
    existing_lib = find_drive_root() / "Grim Dark" / "04_Visual_Reference_Library" / "04_Gothic_Brutalist_Ruins_References"
    curated_local = [
        ("12_Industrial_Landschaftspark_Duisburg_Blast_Furnace_2.jpg", "Landschaftspark Duisburg Blast Furnace 2"),
        ("13_Industrial_Landschaftspark_Duisburg_Blast_Furnace_5.jpg", "Landschaftspark Duisburg Blast Furnace 5"),
        ("14_Industrial_Zeche_Zollverein_Complex.jpg", "Zeche Zollverein Industrial Complex"),
        ("07_Brutalist_Vienna_Flak_Tower_Augarten.jpg", "Vienna Flak Tower Concrete Citadel"),
    ]
    idx = 0
    for src_name, label in curated_local:
        src = existing_lib / src_name
        if src.exists():
            idx += 1
            dst = out_dir / f"IND_{idx:02d}_{safe_slug(label)}.jpg"
            shutil.copy2(src, dst)
            with Image.open(dst) as im:
                w, h = im.size
            results.append({
                "path": str(dst),
                "width": w,
                "height": h,
                "category": "real_world_industrial",
                "source": "Wikimedia Commons (Studio Verified)",
                "title": label,
                "license": "CC / Public Domain",
            })
            print(f"    [OK-LOCAL] {dst.name} ({w}x{h})")

    # Fetch fresh Wikimedia Commons industrial cylindrical tanks, riveted boilers, silos, pressure vessels, catwalks
    queries = [
        ("oil refinery storage tanks catwalk", "Refinery_Storage_Tanks"),
        ("horizontal pressure vessel steel tank", "Horizontal_Pressure_Tank"),
        ("steel water tower tank", "Industrial_Water_Tower"),
        ("riveted steam boiler", "Riveted_Steel_Boiler"),
        ("industrial steel silo hopper", "Steel_Hopper_Silo"),
        ("industrial pipe manifold valves", "Pipe_Manifold_Valves"),
        ("industrial bolted manhole hatch", "Bolted_Pressure_Hatch"),
    ]
    seen_titles = set()
    for q, tag in queries:
        u = (
            "https://commons.wikimedia.org/w/api.php?action=query&generator=search"
            f"&gsrsearch={urllib.parse.quote(q)}&gsrnamespace=6&gsrlimit=6"
            "&prop=imageinfo&iiprop=url|size|mime|extmetadata&iiurlwidth=1200&format=json"
        )
        try:
            data = fetch_json(u)
        except Exception as e:
            print(f"  WM query err ({q}): {e}")
            continue
        pages = data.get("query", {}).get("pages", {})
        got = 0
        for p in pages.values():
            title = p.get("title", "")
            if title in seen_titles:
                continue
            ii = (p.get("imageinfo") or [{}])[0]
            mime = ii.get("mime", "")
            w, h = int(ii.get("width", 0)), int(ii.get("height", 0))
            if mime not in ("image/jpeg", "image/png") or min(w, h) < 600:
                continue
            dl_url = ii.get("thumburl") or ii.get("url")
            if not dl_url:
                continue
            seen_titles.add(title)
            idx += 1
            fname = f"IND_{idx:02d}_{tag}_{safe_slug(Path(title.replace('File:', '')).stem, 24)}.jpg"
            info = download_image(dl_url, out_dir / fname, min_side=400)
            if info:
                ext = ii.get("extmetadata", {})
                lic = ext.get("LicenseShortName", {}).get("value", "Wikimedia Commons")
                info.update({
                    "category": "real_world_industrial",
                    "source": f"Wikimedia Commons ({lic})",
                    "title": title.replace("File:", ""),
                    "license": lic,
                    "commons_page": "https://commons.wikimedia.org/wiki/" + urllib.parse.quote(title.replace(" ", "_")),
                })
                results.append(info)
                got += 1
                print(f"    [OK-WM] {fname} ({info['width']}x{info['height']}) [{lic}]")
                time.sleep(1.1)
            if got >= 1:
                break
        time.sleep(0.8)
    return results


def main() -> None:
    ref_root = get_suite_root() / "01_Reference_Research"
    dir_can = ref_root / "01_Existing_Can_And_Pringles_Terrain"
    dir_ind = ref_root / "02_Real_World_Industrial_Architecture"
    # Clean previous partial run so numbering is spotless
    for d in (dir_can, dir_ind):
        if d.exists():
            shutil.rmtree(d)
        d.mkdir(parents=True, exist_ok=True)

    mf_items = harvest_miniforall_site(dir_can)
    cq_items = harvest_cqterrain_github(dir_can)
    ind_items = harvest_wikimedia_industrial(dir_ind)

    existing = mf_items + cq_items
    manifest = {
        "suite_root": str(get_suite_root()),
        "reference_root": str(ref_root),
        "existing_can_terrain_count": len(existing),
        "real_world_industrial_count": len(ind_items),
        "existing_can_terrain": existing,
        "real_world_industrial": ind_items,
    }
    (ref_root / "REFERENCE_MANIFEST.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    if existing:
        tiles = [(f"{Path(it['path']).stem[:26]} | {it['source'][:24]}", open_rgb(Path(it["path"]))) for it in existing[:16]]
        compose_grid_sheet(
            tiles,
            ref_root / "_CONTACT_SHEET_01_Existing_Can_Terrain.jpg",
            cols=4,
            tile_size=(440, 440),
            title=f"Reference Benchmark 01: Existing Upcycled Can/Tube & Modular Terrain ({len(tiles)} Examples)",
        )
    if ind_items:
        tiles = [(f"{Path(it['path']).stem[:28]} [{it.get('license', '')[:14]}]", open_rgb(Path(it["path"]))) for it in ind_items[:12]]
        compose_grid_sheet(
            tiles,
            ref_root / "_CONTACT_SHEET_02_Real_World_Industrial_Architecture.jpg",
            cols=4,
            tile_size=(440, 440),
            title=f"Reference Benchmark 02: Real-World Heavy Industrial Silos, Tanks & Catwalks ({len(tiles)} Photos)",
        )

    print(f"\nDONE! Saved {len(existing)} existing terrain refs + {len(ind_items)} real industrial refs to:\n  {ref_root}")


if __name__ == "__main__":
    main()
