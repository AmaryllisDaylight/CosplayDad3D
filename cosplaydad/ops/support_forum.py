#!/usr/bin/env python3
"""
@CosplayDad3D Builder Support & Model Request CLI (Antigravity Bridge)
======================================================================
Connects Antigravity directly to the live `https://cosplaydad3d.web.app`
Support Hub (`cosplaydad_support`) and Logged-In Request Board (`cosplaydad_requests`).

Usage (when user says `"check support"`):
  python scripts/support_forum.py check           # List open/follow-up questions + open model requests
  python scripts/support_forum.py check --all     # List all threads & requests
  python scripts/support_forum.py view <id>       # Show full question, saved photos, & matching Build Guide URLs
  python scripts/support_forum.py reply <id> --message "..." [--solve]
                                                  # Post verified 🛡️ @CosplayDad3D official answer (supports Markdown links!)
  python scripts/support_forum.py requests        # List community model requests sorted by upvotes
  python scripts/support_forum.py request-status <req_id> --status <open|considering|in_progress|published> [--note "..."] [--url "..."]
                                                  # Update official status / note / MakerWorld link on a request
  python scripts/support_forum.py seed            # Seed/update official pinned Knowledge Base guides & starter requests
  python scripts/support_forum.py sync            # Re-sync PDF Build Guides & pwa_public/catalog.json from Google Drive
"""

from __future__ import annotations

import argparse
import base64
import datetime
import json
import os
import secrets
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional

from dotenv import load_dotenv

from cosplaydad.config import find_workspace_root as _find_ws
REPO_ROOT = _find_ws()
load_dotenv(REPO_ROOT / ".env")

SITE_ORIGIN = "https://cosplaydad3d.web.app"
PROJECT_ID = "myairotica"
DOC_ROOT = f"projects/{PROJECT_ID}/databases/(default)/documents"
DB_BASE = f"https://firestore.googleapis.com/v1/{DOC_ROOT}"
COMMIT_URL = f"https://firestore.googleapis.com/v1/{DOC_ROOT}:commit"
PHOTO_CACHE_DIR = REPO_ROOT / "gem_image_studio" / "Tripo_Web_Staging" / "_support_photos"
CATALOG_PATH = REPO_ROOT / "pwa_public" / "catalog.json"

THREAD_LIST_MASK = "&".join(
    f"mask.fieldPaths={f}"
    for f in (
        "title", "body", "category", "model_ref", "model_code",
        "author_name", "author_uid", "status", "pinned",
        "has_official_reply", "has_image", "reply_count",
        "created_at", "updated_at",
    )
)

REQ_LIST_MASK = "&".join(
    f"mask.fieldPaths={f}"
    for f in (
        "title", "body", "request_type", "author_name", "author_uid",
        "status", "vote_count", "official_note", "makerworld_url",
        "has_image", "created_at", "updated_at",
    )
)


def _to_fs_val(val: Any) -> Dict[str, Any]:
    if isinstance(val, bool):
        return {"booleanValue": val}
    if isinstance(val, int):
        return {"integerValue": str(val)}
    if isinstance(val, float):
        return {"doubleValue": val}
    if val is None:
        return {"nullValue": None}
    return {"stringValue": str(val)}


def _from_fs_doc(doc: Dict[str, Any]) -> Dict[str, Any]:
    name = doc.get("name", "")
    doc_id = name.rsplit("/", 1)[-1]
    out: Dict[str, Any] = {"id": doc_id, "_name": name}
    for k, v in (doc.get("fields") or {}).items():
        if "stringValue" in v:
            out[k] = v["stringValue"]
        elif "booleanValue" in v:
            out[k] = bool(v["booleanValue"])
        elif "integerValue" in v:
            out[k] = int(v["integerValue"])
        elif "doubleValue" in v:
            out[k] = float(v["doubleValue"])
        else:
            out[k] = None
    return out


def _http_json(url: str, method: str = "GET", payload: Optional[Dict] = None) -> Dict[str, Any]:
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    headers = {"Content-Type": "application/json"} if data is not None else {}
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=20) as resp:
        raw = resp.read().decode("utf-8")
        return json.loads(raw) if raw else {}


def _get_admin_key() -> str:
    key = os.environ.get("COSPLAYDAD_SUPPORT_ADMIN_KEY", "").strip()
    if not key:
        raise RuntimeError(
            "Missing COSPLAYDAD_SUPPORT_ADMIN_KEY in c:\\P\\CosplayDad3D\\.env"
        )
    return key


def _save_attached_image(prefix_id: str, data_url: str) -> Optional[Path]:
    if not data_url or not data_url.startswith("data:image/"):
        return None
    try:
        header, b64 = data_url.split(",", 1)
        ext = ".png" if "png" in header else ".jpg"
        PHOTO_CACHE_DIR.mkdir(parents=True, exist_ok=True)
        out_p = PHOTO_CACHE_DIR / f"support_{prefix_id}{ext}"
        out_p.write_bytes(base64.b64decode(b64))
        return out_p
    except Exception:
        return None


def _lookup_catalog_hints(model_code: str, model_ref: str) -> Dict[str, Any]:
    if not CATALOG_PATH.exists():
        return {}
    try:
        cat = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
        q = (model_code or model_ref or "").strip().lower()
        if not q:
            return {}
        for m in cat.get("models", []):
            if (
                m["code"].lower() == q
                or m["display"].lower() == q
                or q in m["display"].lower()
            ):
                return {
                    "matched_model": m["display"],
                    "direct_model_help_link": f"{SITE_ORIGIN}/?model={m['code']}",
                    "pinned_kb_link": f"{SITE_ORIGIN}/?thread={m['kb_thread_id']}" if m.get("kb_thread_id") else "",
                    "pdf_build_guides": [
                        {"label": g["label"], "full_url": f"{SITE_ORIGIN}{g['url']}"}
                        for g in (m.get("guide_pdfs") or [])
                    ],
                    "quick_specs": m.get("quick_specs", []),
                }
    except Exception:
        pass
    return {}


def list_threads(include_all: bool = False) -> List[Dict[str, Any]]:
    res = _http_json(f"{DB_BASE}/cosplaydad_support?pageSize=200&{THREAD_LIST_MASK}")
    docs = [_from_fs_doc(d) for d in res.get("documents", [])]
    docs.sort(key=lambda x: x.get("updated_at") or x.get("created_at") or "", reverse=True)
    if not include_all:
        docs = [
            d
            for d in docs
            if d.get("status", "open") == "needs_followup"
            or (d.get("status", "open") == "open" and not bool(d.get("has_official_reply", False)))
        ]
    return docs


def get_thread_with_replies(thread_id: str) -> Dict[str, Any]:
    doc = _http_json(f"{DB_BASE}/cosplaydad_support/{thread_id}")
    thread = _from_fs_doc(doc)
    thread["share_url"] = f"{SITE_ORIGIN}/?thread={thread_id}"

    rep_res = _http_json(f"{DB_BASE}/cosplaydad_support/{thread_id}/replies?pageSize=100")
    replies = [_from_fs_doc(r) for r in rep_res.get("documents", [])]
    replies.sort(key=lambda r: r.get("created_at") or "")

    for r in replies:
        if r.get("image_data"):
            saved_rep = _save_attached_image(f"{thread_id}_{r['id']}", str(r["image_data"]))
            if saved_rep:
                r["local_photo_path"] = str(saved_rep)
            del r["image_data"]

    thread["replies"] = replies
    if thread.get("image_data"):
        saved = _save_attached_image(thread_id, str(thread["image_data"]))
        if saved:
            thread["local_photo_path"] = str(saved)

    hints = _lookup_catalog_hints(str(thread.get("model_code") or ""), str(thread.get("model_ref") or ""))
    if hints:
        thread["suggested_reply_links"] = hints
    return thread


def post_official_reply(
    thread_id: str,
    message: str,
    mark_solved: bool = False,
    author_name: str = "@CosplayDad3D (Kevin)",
) -> Dict[str, Any]:
    admin_key = _get_admin_key()
    raw_doc = _http_json(f"{DB_BASE}/cosplaydad_support/{thread_id}")
    thread = _from_fs_doc(raw_doc)
    rep_res = _http_json(f"{DB_BASE}/cosplaydad_support/{thread_id}/replies?pageSize=100")
    existing_replies = rep_res.get("documents", [])

    now_iso = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
    reply_id = f"rep_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}_{secrets.token_hex(3)}"

    new_count = max(int(thread.get("reply_count") or 0), len(existing_replies)) + 1
    new_status = "solved" if mark_solved else "answered"

    updated_fields = dict(raw_doc.get("fields") or {})
    updated_fields["status"] = _to_fs_val(new_status)
    updated_fields["has_official_reply"] = _to_fs_val(True)
    updated_fields["reply_count"] = _to_fs_val(new_count)
    updated_fields["updated_at"] = _to_fs_val(now_iso)

    writes = [
        {
            "update": {
                "name": f"{DOC_ROOT}/cosplaydad_admin_sigs/{reply_id}",
                "fields": {"secret": _to_fs_val(admin_key), "created_at": _to_fs_val(now_iso)},
            }
        },
        {
            "update": {
                "name": f"{DOC_ROOT}/cosplaydad_admin_sigs/{thread_id}",
                "fields": {"secret": _to_fs_val(admin_key), "created_at": _to_fs_val(now_iso)},
            }
        },
        {
            "update": {
                "name": f"{DOC_ROOT}/cosplaydad_support/{thread_id}/replies/{reply_id}",
                "fields": {
                    "author_name": _to_fs_val(author_name),
                    "body": _to_fs_val(message.strip()),
                    "is_official": _to_fs_val(True),
                    "created_at": _to_fs_val(now_iso),
                },
            },
            "currentDocument": {"exists": False},
        },
        {
            "update": {
                "name": f"{DOC_ROOT}/cosplaydad_support/{thread_id}",
                "fields": updated_fields,
            }
        },
    ]

    _http_json(COMMIT_URL, method="POST", payload={"writes": writes})
    return {
        "ok": True,
        "thread_id": thread_id,
        "share_url": f"{SITE_ORIGIN}/?thread={thread_id}",
        "reply_id": reply_id,
        "status": new_status,
    }


def list_requests(only_open: bool = False) -> List[Dict[str, Any]]:
    res = _http_json(f"{DB_BASE}/cosplaydad_requests?pageSize=200&{REQ_LIST_MASK}")
    docs = [_from_fs_doc(d) for d in res.get("documents", [])]
    docs.sort(key=lambda x: (int(x.get("vote_count") or 0), x.get("created_at") or ""), reverse=True)
    if only_open:
        docs = [d for d in docs if d.get("status", "open") == "open"]
    return docs


def update_request_status(
    req_id: str,
    status: str,
    official_note: Optional[str] = None,
    makerworld_url: Optional[str] = None,
) -> Dict[str, Any]:
    admin_key = _get_admin_key()
    raw_doc = _http_json(f"{DB_BASE}/cosplaydad_requests/{req_id}")
    now_iso = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")

    fields = dict(raw_doc.get("fields") or {})
    fields["status"] = _to_fs_val(status)
    fields["updated_at"] = _to_fs_val(now_iso)
    if official_note is not None:
        fields["official_note"] = _to_fs_val(official_note.strip())
    if makerworld_url is not None:
        fields["makerworld_url"] = _to_fs_val(makerworld_url.strip())

    writes = [
        {
            "update": {
                "name": f"{DOC_ROOT}/cosplaydad_admin_sigs/{req_id}",
                "fields": {"secret": _to_fs_val(admin_key), "created_at": _to_fs_val(now_iso)},
            }
        },
        {
            "update": {
                "name": f"{DOC_ROOT}/cosplaydad_requests/{req_id}",
                "fields": fields,
            }
        },
    ]
    _http_json(COMMIT_URL, method="POST", payload={"writes": writes})
    return {
        "ok": True,
        "request_id": req_id,
        "status": status,
        "share_url": f"{SITE_ORIGIN}/?request={req_id}",
    }


STARTER_KB_THREADS: List[Dict[str, Any]] = [
    {
        "id": "kb_mw60_flinns_lantern_guide",
        "title": "MW_60 Flinn's Lantern (Standard vs. 19\" XL vs. Wall Hook) — PDF Build Guides, Diffusers & ESP32 Code",
        "category": "Flinn's Lantern (MW_60)",
        "model_ref": "MW_60 — Flinn's Lantern (Std / 19\" XL / Hook)",
        "model_code": "MW_60",
        "author_name": "@CosplayDad3D (Kevin)",
        "pinned": True,
        "body": (
            "Official engineering reference and downloadable PDF Build Guides for all three **MW_60 Flinn's Lantern** kits:\n\n"
            "- [📄 Standard 13.1\" Lantern Build Guide & BOM (PDF)](/files/guides/MW_60_Flinns_Lantern_Build_Guide_And_BOM.pdf)\n"
            "- [📄 19-Inch Grand XL Build Guide & BOM (PDF)](/files/guides/MW_60_Flinns_Lantern_XL_19in_Build_Guide_And_BOM.pdf)\n"
            "- [📄 Slide-Lock Wall Sconce Hook Install Guide (PDF)](/files/guides/MW_60_Flinns_Lantern_Wall_Hook_Install_Guide.pdf)\n"
            "- [💻 Copy-Paste Sparkle Motion Mini ESP32 Arduino Code (PDF)](/files/guides/MW_60_Flinns_Lantern_ESP32_Arduino_Code.pdf)"
        ),
        "answer": (
            "**Key Slicer & Wiring Specs Across All 3 Kits:**\n\n"
            "1. **Standard (`13.1\"`) vs. Grand XL (`19.0\"`) Plate Fit:**\n"
            "   - **Standard (`MW_60`)**: Every part (`LED_1` cage `<= 250 mm` with monolithic double-shear hinge lugs) fits a standard **256×256×256 mm** Bambu P1S / X1C / A1 plate.\n"
            "   - **19-Inch XL (`MW_60_XL`)**: Uses `360°`-unbroken vertical keyed spigot plugs on `LED_7` and reinforced `6.8–8.0 mm` gothic mullions.\n\n"
            "2. **Zero-Grid Optical Diffusers (`1.64 mm` Rule):**\n"
            "   - Slice translucent white/clear PLA or PETG diffuser panels at **`0.41 mm` line width × `4` wall loops (`1.64 mm` solid concentric walls)** with **`0%` sparse infill** — zero internal grid shadows when lit!\n\n"
            "3. **Plug-and-Play USB-C + ESP32 Slot:**\n"
            "   - The base pass-through on `LED_6` (`>= 13.5–17.4 mm` wide) accepts overmolded USB-C plugs and the **Adafruit Sparkle Motion Mini (`#6160`, `Pad 33` 5V data)** with zero wire cutting.\n\n"
            "Need help with a specific part or custom LED palette? Reply right below with a photo!"
        ),
    },
    {
        "id": "kb_bracer_pauldron_sizing_straps",
        "title": "Cosplay Bracers & Shoulder Pauldrons — Interactive Fit Calculator, Scaling Math & 1-Inch Strap Rigging",
        "category": "Armor Sizing & Straps",
        "model_ref": "MW_37–MW_61 Wearable Armor Series",
        "model_code": "MW_46",
        "author_name": "@CosplayDad3D (Kevin)",
        "pinned": True,
        "body": (
            "How are `@CosplayDad3D` forearm bracers (`215 mm` scale) and shoulder pauldrons (`220 mm` scale) sized, "
            "and when should you switch from `1-inch` webbing to `3/4-inch` elastic?\n\n"
            "👉 **Try the live tool:** [📐 Open Interactive Armor & Mask Fit Calculator](/?tool=calculator)"
        ),
        "answer": (
            "**Standardized Wearable Armor Dimensions:**\n\n"
            "1. **Default Adult Fit (`100%` Uniform Scale):**\n"
            "   - **Forearm Bracers (`215 mm` tall):** Flared **`>= 62–65 mm`** clear inner wrist cuff, `>= 5.0 mm` smooth anatomical inner shell, and **4 recessed diamond-tip strap slots (`27.8 × 3.8 mm`)** hidden on the inner rear flange.\n"
            "   - **Shoulder Pauldrons (`220 mm` span):** **3-Point Hidden Underside Footman-Bridge Rig (`26.0 × 3.6 mm` loops)** — 1 top collar bridge + 2 outer bicep bridges.\n\n"
            "2. **Webbing & Scale Thresholds:**\n"
            "   - **Down to `92%` bracer scale:** `27.8 mm × 0.92 = 25.6 mm` → standard **1-inch (`25.4 mm`)** nylon webbing or heavy elastic threads right through!\n"
            "   - **Below `90%` scale (`<= 25.0 mm` slot):** Switch to **3/4-inch (`19 mm`)** elastic/webbing with matching 3/4\" side-release buckles — zero mesh edits needed.\n\n"
            "Use the [📐 Armor & Mask Fit Calculator](/?tool=calculator) or reply with your snug wrist circumference in `mm` for custom X/Y/Z numbers!"
        ),
    },
    {
        "id": "kb_embercore_3layer_led_guide",
        "title": "EmberCore 3-Layer LED Armor, Staff Tubes & Holy Hand Grenade — Diffuser Slicing & ESP-NOW Sync",
        "category": "EmberCore LED Armor",
        "model_ref": "MW_01–MW_35 & MW_52 EmberCore Series",
        "model_code": "MW_35",
        "author_name": "@CosplayDad3D (Kevin)",
        "pinned": True,
        "body": (
            "Printing an **EmberCore** illuminated bracer (`MW_01`, `MW_32`, `MW_52`), filigree staff tube (`MW_20`–`MW_29`), "
            "or the **MW_35 Illuminated Holy Hand Grenade**? Here is how the 3-layer optical stack works."
        ),
        "answer": (
            "**EmberCore 3-Layer Illumination Stack:**\n\n"
            "1. **Layer 1 — Outer Openwork Filigree Shell:** Print in dark metallic/matte PLA or PETG (e.g. Bambu Charcoal, Bronze, or Obsidian) so light only escapes through true filigree cutouts without bleeding through walls.\n"
            "2. **Layer 2 — `0.8 mm`–`1.64 mm` Snap Diffuser:** Print in translucent or natural white filament with **100% concentric perimeters (`0%` sparse infill)** for smooth plasma-like glow with zero LED hotspots.\n"
            "3. **Layer 3 — `10 mm` Optical Air-Gap Backplate / Spiral Core:** Keeps `5V` addressable `WS2812B` / `SK6812` LEDs set back from the diffuser so individual diode dots blend completely.\n"
            "4. **Wireless Stage Sync (`0xEC32`):** Flash an Adafruit Sparkle Motion Mini (`#6160`) to sync prop colors wirelessly with the [💡 EmberStage Studio Rig](/?model=EMBERSTAGE) in `< 2 ms`!"
        ),
    },
    {
        "id": "kb_masks_helmets_wig_clasps",
        "title": "Cosplay Masks & Half-Masks (Dottore, Dainsleif, Xiao) — Cheekbone Scaling & Wig-Safe Clasp Rigging",
        "category": "Masks, Props & Decor",
        "model_ref": "MW_62 Dottore / MW_63 Dainsleif / MW_67 Xiao",
        "model_code": "MW_62",
        "author_name": "@CosplayDad3D (Kevin)",
        "pinned": True,
        "body": (
            "How do I measure my face to scale `@CosplayDad3D` cosplay masks (`MW_62`, `MW_63`, `MW_67`) accurately "
            "and wear them over a styled cosplay wig without crushing wig fibers?"
        ),
        "answer": (
            "**Mask Fit & Wig-Safe Rigging Guide:**\n\n"
            "1. **Measure Cheekbone-to-Cheekbone Width (`Bizygomatic Width`):**\n"
            "   - Every adult mask is wrapped around our **`145 mm` adult cosplay head mannequin** with interior clearance for `3 mm` EVA comfort foam pads at the forehead/cheekbones.\n"
            "   - Plug your measurement in millimeters into the [📐 Mask Fit Calculator](/?tool=calculator) (select **Cosplay Mask / Half-Mask**) for your exact Bambu Studio uniform scale %.\n\n"
            "2. **Hidden Strap Bridges & Wig-Safe Clasps:**\n"
            "   - Print the `_StrapBridges_mm.stl` version to thread `1-inch` (`25.4 mm`) or `3/4-inch` (`19 mm`) black elastic straight inside the temple rim, or attach flat wig-comb clips so the mask Parts cleanly *under* wig wefts without denting hairspray styling!"
        ),
    },
    {
        "id": "kb_emberstage_studio_rig_overview",
        "title": "EmberStage Automated Photography & Lighting Rig — Official PDF Build Guides, Sparkle Motion Mini & DMA",
        "category": "EmberStage Studio Rig",
        "model_ref": "EMBERSTAGE — Pi 5 + OAK-D Studio Rig",
        "model_code": "EMBERSTAGE",
        "author_name": "@CosplayDad3D (Kevin)",
        "pinned": True,
        "body": (
            "Download all three official **EmberStage** engineering manuals & firmware PDFs:\n\n"
            "- [📄 EmberStage Master Pi 5 + OAK-D Build Guide (PDF)](/files/guides/EmberStage_Master_Studio_Build_Guide.pdf)\n"
            "- [📄 EmberStage SK6812 RGBNW Softboxes & Rim Towers Guide (PDF)](/files/guides/EmberStage_SK6812_Lights_Build_Guide.pdf)\n"
            "- [💻 EmberStage ESP32 SPI2_HOST DMA Firmware Reference (PDF)](/files/guides/EmberStage_ESP32_Firmware_Reference.pdf)"
        ),
        "answer": (
            "**EmberStage Hardware Highlights:**\n\n"
            "- **Controller Standard:** **Adafruit Sparkle Motion Mini (`#6160`, `ESP32-U4WDH`)** — built-in `5V` level-shifted data output on **`Pad 33`**, onboard `4A` USB-C fuse, snaps straight into the weighted Rim Tower base (`STL-03C`) and Softbox bay (`STL-02D`).\n"
            "- **Zero Wi-Fi Flicker (`SPI2_HOST` DMA @ `3.2 MHz`):** Eliminates classic ESP32 `RMT` NeoPixel glitches during live `2.4 GHz` Wi-Fi UDP lighting updates (`port 21324`) and `ArduinoOTA` flashing.\n"
            "- **EmberCore Prop Halo Sync (`0xEC32`):** Automatically broadcasts active studio scene colors to wearable props over ESP-NOW."
        ),
    },
    {
        "id": "kb_openscad_parametric_suites",
        "title": "Tabletop Bases, Movement Trays, Mini Book Keychains & OpenSCAD Suites — Magnets, Stickers & Customizing",
        "category": "Tabletop & OpenSCAD",
        "model_ref": "Tabletop Suite / MW_71 Mini Books / Hype Chains",
        "model_code": "TABLETOP_01",
        "author_name": "@CosplayDad3D (Kevin)",
        "pinned": False,
        "body": (
            "Quick guide for customizing magnet pockets, snap-fit base converters, `MW_71` Mini Book stickers, and 2-color Hype Chains:\n\n"
            "- [🎲 Universal Miniature Bases (15–170mm) on MakerWorld](https://makerworld.com/en/models/3713706-universal-miniature-bases-generator-15-170mm)\n"
            "- [🔧 Snap-Fit Base Size Converters (15–160mm) on MakerWorld](https://makerworld.com/en/models/3714660-parametric-miniature-base-size-converters-rings)\n"
            "- [📄 MW_71 Mini Book Sticker Cut & 39-STL Reference (PDF)](/files/guides/MW_71_Mini_Book_Sticker_Cut_And_39STL_Guide.pdf)"
        ),
        "answer": (
            "**Customizing & Printing Tips:**\n\n"
            "1. **Browser or Local OpenSCAD:** Click the green **Customize** button on MakerWorld to generate custom `.3mf`/`.stl` files in your browser, or open locally in **OpenSCAD Nightly (`--backend=manifold`)** for `< 1s` renders.\n"
            "2. **Wargaming Magnet & Penny Clearance:** Default magnet hole clearance is **`+0.15 mm`** for a snug press-fit with a drop of CA glue (`Ø6×2mm` or `Ø5×2mm` N52 magnets), with chamfered zero-support ceilings.\n"
            "3. **MW_71 Mini Book Covers:** Download the [📄 Sticker Cut & 39-STL Reference PDF](/files/guides/MW_71_Mini_Book_Sticker_Cut_And_39STL_Guide.pdf) for exact wrap-around vinyl/sticker dimensions across keychain and shelf scales!"
        ),
    },
    {
        "id": "kb_shelf_dragons_props_printing",
        "title": "Book Dragons & Shelf-Edge Perchers (MW_72–MW_93) — Bambu Studio Detail Settings & Support Tips",
        "category": "Masks, Props & Decor",
        "model_ref": "MW_72–MW_93 Book Dragons & Shelf Perchers",
        "model_code": "MW_72",
        "author_name": "@CosplayDad3D (Kevin)",
        "pinned": False,
        "body": (
            "What layer height, wall generator, and tree support settings give the cleanest scales, fur, and shelf-edge balance "
            "on the `@CosplayDad3D` Book Dragons and Shelf Perchers (`MW_72`–`MW_93`)?"
        ),
        "answer": (
            "**Recommended Bambu Studio Profile for Sculpted Creatures & Shelf Perchers:**\n\n"
            "- **Layer Height:** `0.16 mm` Optimal (or `0.12 mm` High Quality for miniature desk scale) with **Variable Layer Height** enabled on top crowns/snouts.\n"
            "- **Walls & Infill:** **Arachne** wall generator, **3 wall loops**, and **10–12% Gyroid** infill (for hanging shelf-edge perchers like `MW_85` Owl, `MW_87` Otter, or `MW_91` Octopus, bump infill to `15%` or add a tiny dot of museum putty under the front paws!).\n"
            "- **Supports:** **Tree (Auto) → Tree Slim**, **On build plate only** checked, `0.20 mm` Top Z distance (`0.16 mm` for PLA Matte) so chin/wing supports pop right off cleanly."
        ),
    },
]

STARTER_REQUESTS: List[Dict[str, Any]] = [
    {
        "id": "req_seed_kraken_pauldron",
        "title": "Matching Kraken Tentacle Shoulder Pauldron (to pair with MW_46 Kraken Bracer)",
        "request_type": "Wearable Armor",
        "author_name": "NauticalCosplay",
        "author_uid": "seed_community_1",
        "vote_count": 5,
        "status": "considering",
        "official_note": "Love this pairing — planning a 220mm coiled tentacle shoulder dome with our hidden 3-point 1-inch footman-bridge rig!",
        "makerworld_url": "",
        "body": (
            "Printed the MW_46 Kraken Octopus Tentacle Bracer and the hidden 1-inch strap slots worked awesome. "
            "Would love a matching asymmetrical Kraken shoulder pauldron with suckers/tentacles curling over the collar ridge!"
        ),
    },
    {
        "id": "req_seed_parametric_armor_buckles",
        "title": "Parametric Cosplay Armor Strap Buckles, Tri-Glides & D-Rings Generator (1-Inch & 3/4-Inch)",
        "request_type": "Tabletop & OpenSCAD",
        "author_name": "FoamAndFilament",
        "author_uid": "seed_community_2",
        "vote_count": 4,
        "status": "open",
        "official_note": "",
        "makerworld_url": "",
        "body": (
            "An OpenSCAD customizer on MakerWorld to print heavy-duty matching fantasy/sci-fi contoured strap buckles and tri-glide sliders "
            "sized specifically for 1-inch (25.4mm) and 3/4-inch (19mm) nylon webbing when scaling bracers down below 90%!"
        ),
    },
]


def seed_starter_kb() -> None:
    admin_key = _get_admin_key()
    now_iso = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")

    for item in STARTER_KB_THREADS:
        tid = item["id"]
        rid = f"{tid}_official"
        writes = [
            {
                "update": {
                    "name": f"{DOC_ROOT}/cosplaydad_admin_sigs/{tid}",
                    "fields": {"secret": _to_fs_val(admin_key), "created_at": _to_fs_val(now_iso)},
                }
            },
            {
                "update": {
                    "name": f"{DOC_ROOT}/cosplaydad_admin_sigs/{rid}",
                    "fields": {"secret": _to_fs_val(admin_key), "created_at": _to_fs_val(now_iso)},
                }
            },
            {
                "update": {
                    "name": f"{DOC_ROOT}/cosplaydad_support/{tid}",
                    "fields": {
                        "title": _to_fs_val(item["title"]),
                        "body": _to_fs_val(item["body"]),
                        "category": _to_fs_val(item["category"]),
                        "model_ref": _to_fs_val(item["model_ref"]),
                        "model_code": _to_fs_val(item.get("model_code", "")),
                        "author_name": _to_fs_val(item["author_name"]),
                        "author_uid": _to_fs_val(""),
                        "status": _to_fs_val("solved"),
                        "pinned": _to_fs_val(item["pinned"]),
                        "has_official_reply": _to_fs_val(True),
                        "has_image": _to_fs_val(False),
                        "reply_count": _to_fs_val(1),
                        "created_at": _to_fs_val(now_iso),
                        "updated_at": _to_fs_val(now_iso),
                    },
                }
            },
            {
                "update": {
                    "name": f"{DOC_ROOT}/cosplaydad_support/{tid}/replies/{rid}",
                    "fields": {
                        "author_name": _to_fs_val("@CosplayDad3D (Kevin)"),
                        "body": _to_fs_val(item["answer"]),
                        "is_official": _to_fs_val(True),
                        "created_at": _to_fs_val(now_iso),
                    },
                }
            },
        ]
        _http_json(COMMIT_URL, method="POST", payload={"writes": writes})
        print(f"  [Seeded KB] {tid}: {item['title'][:68]}...")

    for req in STARTER_REQUESTS:
        rid = req["id"]
        # Do not overwrite vote_count if already live
        try:
            existing = _http_json(f"{DB_BASE}/cosplaydad_requests/{rid}")
            if existing.get("name"):
                print(f"  [Kept Existing Request] {rid}")
                continue
        except urllib.error.HTTPError:
            pass

        writes = [
            {
                "update": {
                    "name": f"{DOC_ROOT}/cosplaydad_admin_sigs/{rid}",
                    "fields": {"secret": _to_fs_val(admin_key), "created_at": _to_fs_val(now_iso)},
                }
            },
            {
                "update": {
                    "name": f"{DOC_ROOT}/cosplaydad_requests/{rid}",
                    "fields": {
                        "title": _to_fs_val(req["title"]),
                        "body": _to_fs_val(req["body"]),
                        "request_type": _to_fs_val(req["request_type"]),
                        "author_name": _to_fs_val(req["author_name"]),
                        "author_uid": _to_fs_val(req["author_uid"]),
                        "status": _to_fs_val(req["status"]),
                        "vote_count": _to_fs_val(req["vote_count"]),
                        "official_note": _to_fs_val(req["official_note"]),
                        "makerworld_url": _to_fs_val(req["makerworld_url"]),
                        "has_image": _to_fs_val(False),
                        "created_at": _to_fs_val(now_iso),
                        "updated_at": _to_fs_val(now_iso),
                    },
                }
            },
        ]
        _http_json(COMMIT_URL, method="POST", payload={"writes": writes})
        print(f"  [Seeded Request] {rid}: {req['title'][:65]}...")


def main() -> None:
    parser = argparse.ArgumentParser(description="@CosplayDad3D Support & Request CLI")
    sub = parser.add_subparsers(dest="cmd", required=True)

    chk = sub.add_parser("check", help="Check open/follow-up support posts + open model requests")
    chk.add_argument("--all", action="store_true", help="Include solved threads and all requests")

    vw = sub.add_parser("view", help="View full thread details, replies, photos, and suggested guide links")
    vw.add_argument("thread_id", help="Firestore thread document ID")

    rep = sub.add_parser("reply", help="Post an official @CosplayDad3D reply (clickable Markdown links supported!)")
    rep.add_argument("thread_id", help="Firestore thread document ID")
    rep.add_argument("--message", "-m", required=True, help="Reply body (Markdown links & code supported)")
    rep.add_argument("--solve", action="store_true", help="Mark thread as Solved ✅")

    reqs = sub.add_parser("requests", help="List community model requests sorted by upvotes")
    reqs.add_argument("--open-only", action="store_true", help="Only show unreviewed open requests")

    rstat = sub.add_parser("request-status", help="Update status, official note, or live MakerWorld URL on a request")
    rstat.add_argument("request_id", help="Firestore request document ID")
    rstat.add_argument("--status", required=True, choices=["open", "considering", "in_progress", "published"])
    rstat.add_argument("--note", default=None, help="Official @CosplayDad3D status note")
    rstat.add_argument("--url", default=None, help="Live MakerWorld URL when published")

    sub.add_parser("seed", help="Seed official pinned Knowledge Base guides & starter requests")
    sub.add_parser("sync", help="Re-sync PDF Build Guides & pwa_public/catalog.json from Google Drive")

    args = parser.parse_args()
    if args.cmd == "check":
        threads = list_threads(include_all=args.all)
        reqs_list = list_requests(only_open=not args.all)

        if not threads:
            print("✅ Support Q&A Inbox Clear! Zero unanswered builder questions waiting.")
        else:
            label = "All Support Threads" if args.all else "Unanswered / Follow-Up Builder Questions"
            print(f"=== {label} ({len(threads)}) ===")
            for t in threads:
                pin = "📌 " if t.get("pinned") else ""
                photo = " 📷[Photo]" if t.get("has_image") else ""
                print(
                    f"• [{t['id']}] {pin}[{t.get('status','open').upper()}] ({t.get('category','General')}) "
                    f"{t.get('title')}{photo} — by {t.get('author_name')} ({t.get('reply_count',0)} replies)"
                )

        if reqs_list:
            r_label = "All Model Requests" if args.all else "Unreviewed Open Model Requests"
            print(f"\n=== 💡 {r_label} ({len(reqs_list)}) ===")
            for r in reqs_list:
                print(
                    f"• [{r['id']}] ▲{r.get('vote_count',1)} votes [{r.get('status','open').upper()}] "
                    f"({r.get('request_type')}) {r.get('title')} — by {r.get('author_name')}"
                )
    elif args.cmd == "view":
        t = get_thread_with_replies(args.thread_id)
        t_clean = {k: v for k, v in t.items() if k != "image_data"}
        print(json.dumps(t_clean, indent=2, ensure_ascii=False))
    elif args.cmd == "reply":
        res = post_official_reply(args.thread_id, args.message, mark_solved=args.solve)
        print(json.dumps(res, indent=2, ensure_ascii=False))
    elif args.cmd == "requests":
        reqs_list = list_requests(only_open=args.open_only)
        print(f"=== 💡 Community Model Requests ({len(reqs_list)}) ===")
        for r in reqs_list:
            mw = f" -> {r['makerworld_url']}" if r.get("makerworld_url") else ""
            print(
                f"• [{r['id']}] ▲{r.get('vote_count',1)} votes [{r.get('status','open').upper()}] "
                f"({r.get('request_type')}) {r.get('title')} — by {r.get('author_name')}{mw}"
            )
    elif args.cmd == "request-status":
        res = update_request_status(args.request_id, args.status, args.note, args.url)
        print(json.dumps(res, indent=2, ensure_ascii=False))
    elif args.cmd == "seed":
        seed_starter_kb()
    elif args.cmd == "sync":
        from sync_support_catalog import sync_catalog
        sync_catalog()


if __name__ == "__main__":
    main()
