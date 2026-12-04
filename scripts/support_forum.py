#!/usr/bin/env python3
"""
@CosplayDad3D Builder Support Forum CLI (Antigravity Reply Bridge)
==================================================================
Connects Antigravity directly to the live `https://cosplaydad3d.web.app`
Support & Q&A Forum stored in Cloud Firestore (`cosplaydad_support`).

Usage (when user says `"check support"`):
  python scripts/support_forum.py check           # List unanswered/open threads (and save any builder photos)
  python scripts/support_forum.py check --all     # List all threads (open, answered, solved)
  python scripts/support_forum.py view <id>       # Show full question, metadata, photo path, and replies
  python scripts/support_forum.py reply <id> --message "..." [--solve]
                                                  # Post verified 🛡️ @CosplayDad3D official answer!
  python scripts/support_forum.py seed            # Seed official starter Knowledge Base / FAQ threads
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

REPO_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(REPO_ROOT / ".env")

PROJECT_ID = "myairotica"
DB_BASE = f"https://firestore.googleapis.com/v1/projects/{PROJECT_ID}/databases/(default)/documents"
COMMIT_URL = f"https://firestore.googleapis.com/v1/projects/{PROJECT_ID}/databases/(default)/documents:commit"
PHOTO_CACHE_DIR = REPO_ROOT / "gem_image_studio" / "Tripo_Web_Staging" / "_support_photos"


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
    with urllib.request.urlopen(req, timeout=15) as resp:
        raw = resp.read().decode("utf-8")
        return json.loads(raw) if raw else {}


def _get_admin_key() -> str:
    key = os.environ.get("COSPLAYDAD_SUPPORT_ADMIN_KEY", "").strip()
    if not key:
        raise RuntimeError(
            "Missing COSPLAYDAD_SUPPORT_ADMIN_KEY in c:\\P\\CosplayDad3D\\.env"
        )
    return key


def _save_attached_image(thread_id: str, data_url: str) -> Optional[Path]:
    if not data_url or not data_url.startswith("data:image/"):
        return None
    try:
        header, b64 = data_url.split(",", 1)
        ext = ".png" if "png" in header else ".jpg"
        PHOTO_CACHE_DIR.mkdir(parents=True, exist_ok=True)
        out_p = PHOTO_CACHE_DIR / f"support_{thread_id}{ext}"
        out_p.write_bytes(base64.b64decode(b64))
        return out_p
    except Exception:
        return None


def list_threads(include_all: bool = False) -> List[Dict[str, Any]]:
    res = _http_json(f"{DB_BASE}/cosplaydad_support?pageSize=200")
    docs = [_from_fs_doc(d) for d in res.get("documents", [])]
    docs.sort(key=lambda x: (not bool(x.get("pinned")), x.get("updated_at") or x.get("created_at") or ""), reverse=False)
    # Sort newest activity first, with open/unanswered at top when checking inbox
    docs.sort(key=lambda x: x.get("updated_at") or x.get("created_at") or "", reverse=True)
    if not include_all:
        docs = [
            d
            for d in docs
            if d.get("status", "open") in ("open", "needs_followup")
            and not bool(d.get("has_official_reply", False))
        ]
    return docs


def get_thread_with_replies(thread_id: str) -> Dict[str, Any]:
    doc = _http_json(f"{DB_BASE}/cosplaydad_support/{thread_id}")
    thread = _from_fs_doc(doc)
    rep_res = _http_json(f"{DB_BASE}/cosplaydad_support/{thread_id}/replies?pageSize=100")
    replies = [_from_fs_doc(r) for r in rep_res.get("documents", [])]
    replies.sort(key=lambda r: r.get("created_at") or "")
    thread["replies"] = replies
    if thread.get("image_data"):
        saved = _save_attached_image(thread_id, str(thread["image_data"]))
        if saved:
            thread["local_photo_path"] = str(saved)
    return thread


def post_official_reply(
    thread_id: str,
    message: str,
    mark_solved: bool = False,
    author_name: str = "@CosplayDad3D (Kevin)",
) -> Dict[str, Any]:
    admin_key = _get_admin_key()
    thread = get_thread_with_replies(thread_id)
    now_iso = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
    reply_id = f"rep_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}_{secrets.token_hex(3)}"

    new_count = int(thread.get("reply_count") or len(thread.get("replies", []))) + 1
    new_status = "solved" if mark_solved else "answered"

    doc_root = f"projects/{PROJECT_ID}/databases/(default)/documents"
    writes = [
        # 1. Write cryptographic admin proof for replyId (write-only collection)
        {
            "update": {
                "name": f"{doc_root}/cosplaydad_admin_sigs/{reply_id}",
                "fields": {
                    "secret": _to_fs_val(admin_key),
                    "created_at": _to_fs_val(now_iso),
                },
            }
        },
        # 2. Write cryptographic admin proof for threadId status update
        {
            "update": {
                "name": f"{doc_root}/cosplaydad_admin_sigs/{thread_id}",
                "fields": {
                    "secret": _to_fs_val(admin_key),
                    "created_at": _to_fs_val(now_iso),
                },
            }
        },
        # 3. Create official reply document
        {
            "update": {
                "name": f"{doc_root}/cosplaydad_support/{thread_id}/replies/{reply_id}",
                "fields": {
                    "author_name": _to_fs_val(author_name),
                    "body": _to_fs_val(message.strip()),
                    "is_official": _to_fs_val(True),
                    "created_at": _to_fs_val(now_iso),
                },
            },
            "currentDocument": {"exists": False},
        },
        # 4. Update parent thread status & counters
        {
            "update": {
                "name": f"{doc_root}/cosplaydad_support/{thread_id}",
                "fields": {
                    "title": _to_fs_val(thread.get("title", "")),
                    "body": _to_fs_val(thread.get("body", "")),
                    "category": _to_fs_val(thread.get("category", "General")),
                    "model_ref": _to_fs_val(thread.get("model_ref", "")),
                    "author_name": _to_fs_val(thread.get("author_name", "Builder")),
                    "status": _to_fs_val(new_status),
                    "pinned": _to_fs_val(bool(thread.get("pinned", False))),
                    "has_official_reply": _to_fs_val(True),
                    "reply_count": _to_fs_val(new_count),
                    "created_at": _to_fs_val(thread.get("created_at", now_iso)),
                    "updated_at": _to_fs_val(now_iso),
                    **(
                        {"image_data": _to_fs_val(thread["image_data"])}
                        if thread.get("image_data")
                        else {}
                    ),
                },
            }
        },
    ]

    _http_json(COMMIT_URL, method="POST", payload={"writes": writes})
    return {"ok": True, "thread_id": thread_id, "reply_id": reply_id, "status": new_status}


STARTER_KB_THREADS = [
    {
        "id": "kb_mw60_flinns_lantern_guide",
        "title": "MW_60 Flinn's Lantern (Standard vs. 19\" XL vs. Wall Hook) — Sizing, Diffusers & USB-C Wiring",
        "category": "Flinn's Lantern (MW_60)",
        "model_ref": "MW_60_Flinns_Lantern / XL_19in / Wall_Hook",
        "author_name": "@CosplayDad3D (Kevin)",
        "pinned": True,
        "body": (
            "Quick reference for anyone printing any of the three **MW_60 Flinn's Lantern** kits "
            "(Standard Cosplay Carry, 19-inch XL Display Version, or the Matching Wall Mount Hook):\n\n"
            "- Which version fits a standard 256×256×256 mm Bambu P1S / P2S / X1C / A1 plate?\n"
            "- How do I print the optical diffusers without seeing infill lines when lit?\n"
            "- Does an overmolded USB-C cable fit straight through the base without cutting and soldering?"
        ),
        "answer": (
            "Here is the exact breakdown across all 3 **MW_60** packages:\n\n"
            "1. **Standard vs. 19\" XL Build Volumes**:\n"
            "   - **Standard (`MW_60_Flinns_Lantern`)**: Every part (`LED_1` cage <= 250 mm with uncut monolithic double-shear hinge lugs) prints cleanly on a standard **256×256×256 mm** Bambu plate.\n"
            "   - **19-inch XL (`MW_60_Flinns_Lantern_XL_19in`)**: Uses `360°`-unbroken vertical keyed spigot plugs on `LED_7` and reinforced `6.8–8.0 mm` gothic mullions for large-scale display.\n"
            "   - **Wall Mount Hook (`MW_60_Flins_Lantern_Wall_Hook`)**: Dedicated wall bracket engineered to hang the lantern cleanly as room/studio decor.\n\n"
            "2. **Zero-Grid Optical Diffusers (`1.64 mm` Rule)**:\n"
            "   - Slice all translucent white/clear PETG or PLA diffuser panels with **0.41 mm line width × 4 wall loops (`1.64 mm` solid concentric walls)** and **0% sparse infill**. That eliminates any internal infill shadow lattice when lit!\n\n"
            "3. **Plug-and-Play USB-C + ESP32 Slot**:\n"
            "   - The rear/bottom pass-through slot on `LED_6` is sized `>= 13.5–17.4 mm` wide so standard overmolded USB-C plugs and **Adafruit Sparkle Motion Mini (`#6160`)** ESP32 boards slide straight through with zero wire cutting.\n\n"
            "Drop a reply below (or start a new thread with a photo!) if you want help dialing in your slicer profile or LED animations."
        ),
    },
    {
        "id": "kb_bracer_pauldron_sizing_straps",
        "title": "Cosplay Bracers & Shoulder Pauldrons — Wrist Sizing, Scaling Math & 1-Inch Strap Rigging",
        "category": "Armor Sizing & Straps",
        "model_ref": "MW_38–MW_62 Armor Series",
        "author_name": "@CosplayDad3D (Kevin)",
        "pinned": True,
        "body": (
            "How are the `@CosplayDad3D` forearm bracers (`215 mm` scale) and shoulder pauldrons (`220 mm` scale) "
            "sized out of the box, and how far can I scale them down before `1-inch` (`25.4 mm`) nylon webbing gets tight?"
        ),
        "answer": (
            "Great question — every `_StrapSlots_mm.stl` bracer and `_StrapBridges_mm.stl` pauldron follows standardized dimensions:\n\n"
            "1. **Default Adult Fit (`100%` Scale)**:\n"
            "   - **Forearm Bracers (`215 mm` tall)**: Clear inner wrist opening is flared to **`>= 62–65 mm`** with a smooth `>= 5.0 mm` anatomical inner shell and **4 recessed diamond-tip strap slots (`27.8 × 3.8 mm`)** hidden on the inner rear flange.\n"
            "   - **Shoulder Pauldrons (`220 mm` wide)**: Uses a **3-Point Hidden Underside Footman-Bridge Rig (`26.0 × 3.6 mm` loops)** — 1 top-center collar loop + 2 outer-edge bicep loops.\n\n"
            "2. **Scaling Down for Smaller Wrists / Youth Cosplay**:\n"
            "   - Down to **`92%` uniform scale**, `27.8 mm × 0.92 = 25.57 mm`, so standard **1-inch (`25.4 mm`)** webbing or elastic still threads cleanly!\n"
            "   - Below **`90%` scale** (`<= 25.0 mm` slot width), simply switch to **3/4-inch (`19 mm`)** elastic/webbing with matching 3/4\" side-release buckles — zero CAD edits needed.\n\n"
            "If you have a specific wrist/forearm circumference in millimeters, post your measurements + which `MW_XX` model you're printing and I'll give you exact X/Y/Z scale percentages!"
        ),
    },
    {
        "id": "kb_emberstage_studio_rig_overview",
        "title": "EmberStage Automated Photography & Lighting Rig — Hardware BOM, Sparkle Motion Mini #6160 & Wi-Fi DMA",
        "category": "EmberStage Studio Rig",
        "model_ref": "09_EmberStage_Studio_Lighting_Rig",
        "author_name": "@CosplayDad3D (Kevin)",
        "pinned": True,
        "body": (
            "Building the **EmberStage** Raspberry Pi 5 + Luxonis `OAK-D` + wireless `SK6812 RGBNW` studio rig? "
            "Here's why we standardized on the Adafruit Sparkle Motion Mini (`#6160`) and `SPI2_HOST` DMA."
        ),
        "answer": (
            "**EmberStage Key Engineering Notes:**\n\n"
            "- **Why Adafruit Sparkle Motion Mini (`#6160`, `ESP32-U4WDH`)?** Built-in `5V` level-shifted data output on **`Pad 33`**, `4A` USB-C fuse protection, compact footprint that snaps straight into the weighted Rim Tower base (`STL-03C`) and Softbox bay (`STL-02D`).\n"
            "- **Zero Wi-Fi Flicker (`SPI2_HOST` DMA @ `3.2 MHz`)**: Standard Arduino `RMT` NeoPixel drivers glitch under heavy `2.4 GHz` Wi-Fi UDP traffic. Our EmberStage sketches drive `SK6812 RGBNW` / `WS2812B` over hardware `SPI2_HOST` DMA so live `21324` UDP lighting adjustments and `ArduinoOTA` updates are 100% glitch-free.\n"
            "- **EmberCore Prop Sync (`0xEC32` ESP-NOW)**: The Stage Backlight node bridges scene colors directly to wearable EmberCore armor and props in `< 2 ms`.\n\n"
            "Ask any wiring, `SESO-HC-02` MOSFET mod, Pi 5 `DepthAI`, or STL printing questions in the **EmberStage Studio Rig** category!"
        ),
    },
    {
        "id": "kb_openscad_parametric_suites",
        "title": "Parametric OpenSCAD Suites (Tabletop Bases, Movement Trays, Chainmail & Snowflakes) — Customizing Tips",
        "category": "Tabletop & OpenSCAD",
        "model_ref": "Parametric Suites",
        "author_name": "@CosplayDad3D (Kevin)",
        "pinned": False,
        "body": (
            "How do I customize magnet pocket diameters (`Ø6×2mm`, `Ø5×2mm`, US Penny weights) or custom sizes "
            "in the Universal Tabletop Base, Movement Tray, Converter, and Snowflake `.scad` files?"
        ),
        "answer": (
            "You have two easy ways to customize any `@CosplayDad3D` `.scad` generator:\n\n"
            "1. **On MakerWorld**: Click the green **Customize** button right on the model page to adjust diameter, rank-and-file grid (`5×2`, staggered contour), magnet hole clearance (default `+0.15 mm` press-fit), or penny weight pockets in your browser and export a ready-to-print `.3mf` or `.stl`.\n"
            "2. **Locally in OpenSCAD (2021.01+ or Nightly Manifold)**: Open the `.scad` file, open **Window → Customizer**, tweak any slider, press `F6` (Render) and `F7` (Export STL).\n\n"
            "Need a custom Hype Chain team word link or special base adapter size? Post a request in **Custom & Slicer Help**!"
        ),
    },
]


def seed_starter_kb() -> None:
    admin_key = _get_admin_key()
    doc_root = f"projects/{PROJECT_ID}/databases/(default)/documents"
    now_iso = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")

    for item in STARTER_KB_THREADS:
        tid = item["id"]
        rid = f"{tid}_official"
        writes = [
            {
                "update": {
                    "name": f"{doc_root}/cosplaydad_admin_sigs/{tid}",
                    "fields": {"secret": _to_fs_val(admin_key), "created_at": _to_fs_val(now_iso)},
                }
            },
            {
                "update": {
                    "name": f"{doc_root}/cosplaydad_admin_sigs/{rid}",
                    "fields": {"secret": _to_fs_val(admin_key), "created_at": _to_fs_val(now_iso)},
                }
            },
            {
                "update": {
                    "name": f"{doc_root}/cosplaydad_support/{tid}",
                    "fields": {
                        "title": _to_fs_val(item["title"]),
                        "body": _to_fs_val(item["body"]),
                        "category": _to_fs_val(item["category"]),
                        "model_ref": _to_fs_val(item["model_ref"]),
                        "author_name": _to_fs_val(item["author_name"]),
                        "status": _to_fs_val("solved"),
                        "pinned": _to_fs_val(item["pinned"]),
                        "has_official_reply": _to_fs_val(True),
                        "reply_count": _to_fs_val(1),
                        "created_at": _to_fs_val(now_iso),
                        "updated_at": _to_fs_val(now_iso),
                    },
                }
            },
            {
                "update": {
                    "name": f"{doc_root}/cosplaydad_support/{tid}/replies/{rid}",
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
        print(f"  [Seeded KB] {tid}: {item['title'][:65]}...")


def main() -> None:
    parser = argparse.ArgumentParser(description="@CosplayDad3D Builder Support Forum CLI")
    sub = parser.add_subparsers(dest="cmd", required=True)

    chk = sub.add_parser("check", help="Check open/unanswered support posts from builders")
    chk.add_argument("--all", action="store_true", help="Include answered and solved threads")

    vw = sub.add_parser("view", help="View full thread details and replies")
    vw.add_argument("thread_id", help="Firestore thread document ID")

    rep = sub.add_parser("reply", help="Post an official @CosplayDad3D reply")
    rep.add_argument("thread_id", help="Firestore thread document ID")
    rep.add_argument("--message", "-m", required=True, help="Reply body (Markdown supported)")
    rep.add_argument("--solve", action="store_true", help="Mark thread as Solved ✅")

    sub.add_parser("seed", help="Seed starter pinned FAQ / Knowledge Base threads")

    args = parser.parse_args()
    if args.cmd == "check":
        threads = list_threads(include_all=args.all)
        if not threads:
            print("✅ Support Inbox Clear! Zero unanswered builder questions waiting on cosplaydad3d.web.app.")
            return
        label = "All Support Threads" if args.all else "Unanswered Builder Questions"
        print(f"=== {label} ({len(threads)}) ===")
        for t in threads:
            pin = "📌 " if t.get("pinned") else ""
            photo = " 📷[Has Photo]" if t.get("image_data") else ""
            print(
                f"• [{t['id']}] {pin}[{t.get('status','open').upper()}] ({t.get('category','General')}) "
                f"{t.get('title')}{photo} — by {t.get('author_name')} ({t.get('reply_count',0)} replies)"
            )
            if not args.all and t.get("image_data"):
                saved = _save_attached_image(t["id"], str(t["image_data"]))
                if saved:
                    print(f"    Saved builder photo for inspection: {saved}")
    elif args.cmd == "view":
        t = get_thread_with_replies(args.thread_id)
        t_clean = {k: v for k, v in t.items() if k != "image_data"}
        print(json.dumps(t_clean, indent=2))
    elif args.cmd == "reply":
        res = post_official_reply(args.thread_id, args.message, mark_solved=args.solve)
        print(json.dumps(res, indent=2))
    elif args.cmd == "seed":
        seed_starter_kb()


if __name__ == "__main__":
    main()
