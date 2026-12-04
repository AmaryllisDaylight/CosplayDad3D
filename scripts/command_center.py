#!/usr/bin/env python3
"""
@CosplayDad3D Local Desktop Pipeline Command Center (http://127.0.0.1:5055)
===========================================================================
Replaces the retired `myairotica` cloud-sync review app with a zero-lag local
desktop publishing & workflow hub across `G:\\My Drive\\!cosplaydad3d`:

1. MakerWorld 2-Wave Funnel (All MW_01..MW_69+ models & Parametric Suites):
   - Auto-detects STL count, Real Print Photos, .3MF profiles, AL Lock, and MakerWorld_Ready/ kits.
   - Wave 1 ("Raw EmberStage Launch") vs Wave 2 ("Optional Hero Paint Queue") filters.
   - 1-click native Windows Explorer folder open + 1-click Copy Title / Tags / Description.
   - Persistent local state (`!cosplaydad3d/pipeline_state.json` — auto-synced via Google Drive).
2. EmberStage Inbox (`01_Inbox_Drop/Studio_*`):
   - Preview OAK-D captures, inspect telemetry, pick target model, and 1-click Polish & Route!
3. Desktop Instagram Queue (`02_Ready_To_Post/`):
   - Copy caption, pop open `Instagram_Carousel/` in Explorer, and 1-click Mark Posted & Archive.
"""

from __future__ import annotations

import datetime
import json
import os
import re
import sys
from pathlib import Path
from typing import Dict, List, Optional

from flask import Flask, Response, abort, jsonify, request, send_file

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from cms_manager import ARCHIVE_DIR, READY_DIR, mark_batch_posted, parse_post_copy
from emberstage_ingest import (
    ingest_studio_shoot,
    list_all_project_targets,
    scan_inbox_studio_shoots,
)
from mw_pipeline import is_mw_locked
from path_config import find_drive_root

DRIVE_ROOT = find_drive_root()
MW_DIR = DRIVE_ROOT / "04_MakerWorld_Models"
TABLETOP_DIR = DRIVE_ROOT / "07_Universal_Tabletop_Base_And_Tray_Suite"
EMBERSTAGE_DIR = DRIVE_ROOT / "09_EmberStage_Studio_Lighting_Rig"
STATE_PATH = DRIVE_ROOT / "pipeline_state.json"

IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp"}

app = Flask(__name__)


def load_state() -> Dict:
    if STATE_PATH.exists():
        try:
            return json.loads(STATE_PATH.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {"models": {}}


def save_state(state: Dict) -> None:
    state["updated_at"] = datetime.datetime.now().isoformat(timespec="seconds")
    STATE_PATH.write_text(json.dumps(state, indent=2), encoding="utf-8")


def parse_model_listing(md_path: Path) -> Dict[str, str]:
    """Extract clean Title, Tags, and Description from MODEL_LISTING.md or MakerWorld docs."""
    res = {"title": "", "tags": "", "description": ""}
    if not md_path.exists():
        return res
    try:
        txt = md_path.read_text(encoding="utf-8", errors="ignore")
    except Exception:
        return res

    m_title = re.search(r"^#\s+(.+)$", txt, re.MULTILINE)
    if m_title:
        res["title"] = re.sub(r"^MW_\d+[A-Za-z]*\s*[—\-:]\s*", "", m_title.group(1)).strip()

    m_tags = re.search(r"(?:Tags|Keywords)\s*[:\*]+\s*([^\n]+)", txt, re.IGNORECASE)
    if m_tags:
        res["tags"] = m_tags.group(1).strip(" `*")

    # Extract description section if present, else clean full text
    m_desc = re.search(
        r"##\s*(?:MakerWorld\s+)?Description[^\n]*\n(.*?)(?:\n##\s+|\Z)",
        txt,
        re.IGNORECASE | re.DOTALL,
    )
    res["description"] = (m_desc.group(1) if m_desc else txt).strip()
    return res


def pick_best_thumbnail(proj_dir: Path) -> Optional[Path]:
    """Find best cover thumbnail (MakerWorld_Ready > real print photo > clay render > concept)."""
    mw_ready = proj_dir / "MakerWorld_Ready"
    if mw_ready.exists():
        imgs = sorted([p for p in mw_ready.iterdir() if p.is_file() and p.suffix.lower() in IMAGE_EXTS])
        if imgs:
            return imgs[0]

    rp = proj_dir / "07_Real_Print_Photos"
    if rp.exists():
        imgs = sorted([p for p in rp.iterdir() if p.is_file() and p.suffix.lower() in IMAGE_EXTS])
        real_first = [p for p in imgs if "MatCap_Clay_Render" not in p.name]
        if real_first:
            return real_first[0]
        if imgs:
            return imgs[0]

    for sub in ("02_Paint_And_Finish_Concepts", "01_4Pose_Turnarounds", "02_CAD_Renders_And_Diagrams"):
        sd = proj_dir / sub
        if sd.exists():
            imgs = sorted([p for p in sd.iterdir() if p.is_file() and p.suffix.lower() in IMAGE_EXTS])
            if imgs:
                return imgs[0]

    imgs = sorted([p for p in proj_dir.rglob("*") if p.is_file() and p.suffix.lower() in IMAGE_EXTS])
    return imgs[0] if imgs else None


def collect_all_pipeline_models() -> List[Dict]:
    state = load_state().get("models", {})
    items: List[Dict] = []

    # 1. All MW_01..MW_69+ folders (including all 3 MW_60_* variants!)
    if MW_DIR.exists():
        for d in sorted(MW_DIR.iterdir()):
            if not d.is_dir() or not d.name.startswith("MW_"):
                continue
            stls = list((d / "05_Final_STL_Under500k").glob("*.stl")) if (d / "05_Final_STL_Under500k").exists() else []
            profiles = list((d / "06_Bambu_3MF_Profile").glob("*.3mf")) if (d / "06_Bambu_3MF_Profile").exists() else []
            mw_ready_dir = d / "MakerWorld_Ready"
            has_mw_ready = mw_ready_dir.exists() and any(mw_ready_dir.iterdir())
            if not profiles and has_mw_ready:
                profiles = list(mw_ready_dir.glob("*.3mf"))

            rp_dir = d / "07_Real_Print_Photos"
            real_photos = []
            clay_renders = []
            if rp_dir.exists():
                for p in sorted(rp_dir.iterdir()):
                    if p.is_file() and p.suffix.lower() in IMAGE_EXTS:
                        if "MatCap_Clay_Render" in p.name or p.name.startswith(("08_", "09_")):
                            clay_renders.append(p)
                        else:
                            real_photos.append(p)

            listing = parse_model_listing(d / "MODEL_LISTING.md")
            parts = d.name.split("_", 2)
            code = f"{parts[0]}_{parts[1]}" if len(parts) >= 2 else d.name
            nice_name = listing["title"] or (parts[2].replace("_", " ") if len(parts) >= 3 else d.name)

            st_entry = state.get(d.name, {})
            printed = bool(st_entry.get("printed", len(real_photos) > 0))
            shot_emberstage = bool(
                st_entry.get(
                    "shot_emberstage",
                    any("emberstage" in p.name.lower() for p in real_photos),
                )
            )
            published_mw = bool(st_entry.get("published_mw", False))
            paint_queue = bool(st_entry.get("paint_queue", False))
            painted = bool(st_entry.get("painted", False))
            notes = str(st_entry.get("notes", ""))

            # Compute primary funnel bucket
            if published_mw:
                stage = "published"
            elif has_mw_ready:
                stage = "ready_to_upload"
            elif len(stls) > 0 and len(real_photos) > 0:
                stage = "five_yard_line"  # Has STL + Real Photos -> just needs .3MF / MakerWorld_Ready!
            elif len(stls) > 0:
                stage = "needs_emberstage"  # Has STL -> ready for Wave 1 raw shoot!
            else:
                stage = "cad_wip"

            thumb = pick_best_thumbnail(d)
            thumb_rel = str(thumb.relative_to(DRIVE_ROOT)).replace("\\", "/") if thumb else ""

            items.append(
                {
                    "id": d.name,
                    "code": code,
                    "title": nice_name,
                    "category": "Sculpted & Kit Models",
                    "locked_al": is_mw_locked(d.name),
                    "rel_dir": f"04_MakerWorld_Models/{d.name}",
                    "stl_count": len(stls),
                    "profile_3mf_count": len(profiles),
                    "real_photo_count": len(real_photos),
                    "clay_render_count": len(clay_renders),
                    "has_mw_ready": has_mw_ready,
                    "printed": printed,
                    "shot_emberstage": shot_emberstage,
                    "published_mw": published_mw,
                    "paint_queue": paint_queue,
                    "painted": painted,
                    "notes": notes,
                    "stage": stage,
                    "thumb": thumb_rel,
                    "copy_title": listing["title"] or nice_name,
                    "copy_tags": listing["tags"],
                    "copy_desc": listing["description"],
                }
            )

    # 2. Parametric Tabletop Suite (4 sub-products) & EmberStage Rig
    if TABLETOP_DIR.exists():
        for d in sorted(TABLETOP_DIR.iterdir()):
            if d.is_dir() and re.match(r"^\d{2}_", d.name) and not d.name.startswith("00_"):
                mid = f"Tabletop_{d.name}"
                mw_ready_dir = d / "MakerWorld_Ready"
                has_mw_ready = mw_ready_dir.exists() and any(mw_ready_dir.iterdir())
                profiles = list(d.rglob("*.3mf"))
                stls = list(d.rglob("*.stl")) + list(d.rglob("*.scad"))
                st_entry = state.get(mid, {})
                published_mw = bool(st_entry.get("published_mw", False))
                thumb = pick_best_thumbnail(d)
                thumb_rel = str(thumb.relative_to(DRIVE_ROOT)).replace("\\", "/") if thumb else ""
                items.append(
                    {
                        "id": mid,
                        "code": f"SCAD_{d.name[:2]}",
                        "title": d.name[3:].replace("_", " "),
                        "category": "Parametric OpenSCAD Suite",
                        "locked_al": False,
                        "rel_dir": f"07_Universal_Tabletop_Base_And_Tray_Suite/{d.name}",
                        "stl_count": len(stls),
                        "profile_3mf_count": len(profiles),
                        "real_photo_count": 1 if has_mw_ready else 0,
                        "clay_render_count": 1,
                        "has_mw_ready": has_mw_ready,
                        "printed": bool(st_entry.get("printed", True)),
                        "shot_emberstage": bool(st_entry.get("shot_emberstage", False)),
                        "published_mw": published_mw,
                        "paint_queue": bool(st_entry.get("paint_queue", False)),
                        "painted": bool(st_entry.get("painted", False)),
                        "notes": str(st_entry.get("notes", "")),
                        "stage": "published" if published_mw else ("ready_to_upload" if has_mw_ready else "needs_emberstage"),
                        "thumb": thumb_rel,
                        "copy_title": d.name[3:].replace("_", " "),
                        "copy_tags": "tabletop, miniature bases, wargaming, openscad, parametric",
                        "copy_desc": "",
                    }
                )

    return items


def collect_ig_queue() -> List[Dict]:
    batches: List[Dict] = []
    if not READY_DIR.exists():
        return batches
    for bdir in sorted(READY_DIR.iterdir()):
        if not bdir.is_dir() or not bdir.name.startswith("Batch_"):
            continue
        meta = parse_post_copy(bdir / "POST_COPY.md")
        ig_dir = bdir / "Instagram_Carousel"
        slides = []
        if ig_dir.exists():
            for p in sorted(ig_dir.iterdir()):
                if p.is_file() and not p.name.endswith(".poster.jpg"):
                    if p.suffix.lower() in IMAGE_EXTS:
                        slides.append(str(p.relative_to(DRIVE_ROOT)).replace("\\", "/"))
                    elif p.with_suffix(".poster.jpg").exists():
                        slides.append(str(p.with_suffix(".poster.jpg").relative_to(DRIVE_ROOT)).replace("\\", "/"))
        batches.append(
            {
                "folder": bdir.name,
                "title": meta.get("title") or bdir.name.replace("_", " "),
                "category": meta.get("category", ""),
                "caption": meta.get("ig_caption", ""),
                "mw_note": meta.get("mw_caption", ""),
                "slide_count": len(slides),
                "hero_thumb": slides[0] if slides else "",
                "rel_ig_dir": f"02_Ready_To_Post/{bdir.name}/Instagram_Carousel",
                "rel_dir": f"02_Ready_To_Post/{bdir.name}",
            }
        )
    return batches


@app.route("/api/overview")
def api_overview():
    models = collect_all_pipeline_models()
    shoots = scan_inbox_studio_shoots()
    ig_batches = collect_ig_queue()
    archived_count = sum(1 for d in ARCHIVE_DIR.iterdir() if d.is_dir()) if ARCHIVE_DIR.exists() else 0
    targets = list_all_project_targets()
    return jsonify(
        {
            "drive_root": str(DRIVE_ROOT),
            "models": models,
            "studio_shoots": shoots,
            "ig_batches": ig_batches,
            "archived_ig_count": archived_count,
            "targets": targets,
        }
    )


@app.route("/api/model/update", methods=["POST"])
def api_model_update():
    data = request.json or {}
    mid = str(data.get("id") or "").strip()
    if not mid:
        return jsonify({"error": "Missing model id"}), 400
    st = load_state()
    models_map = st.setdefault("models", {})
    cur = models_map.setdefault(mid, {})
    for key in ("printed", "shot_emberstage", "published_mw", "paint_queue", "painted"):
        if key in data:
            cur[key] = bool(data[key])
    if "notes" in data:
        cur["notes"] = str(data["notes"])
    save_state(st)
    return jsonify({"ok": True, "state": cur})


@app.route("/api/open-folder", methods=["POST"])
def api_open_folder():
    data = request.json or {}
    rel = str(data.get("rel_path") or "").strip("/\\")
    target = (DRIVE_ROOT / Path(rel)).resolve()
    root_res = DRIVE_ROOT.resolve()
    if root_res not in target.parents and target != root_res:
        return jsonify({"error": "Invalid path"}), 403
    open_p = target if target.exists() else target.parent
    if os.name == "nt" and open_p.exists():
        os.startfile(str(open_p))
        return jsonify({"ok": True, "opened": str(open_p)})
    return jsonify({"error": f"Path not found: {target}"}), 404


@app.route("/api/studio/ingest", methods=["POST"])
def api_studio_ingest():
    data = request.json or {}
    shoot = str(data.get("shoot") or "").strip()
    target_id = str(data.get("target_id") or "").strip() or None
    crop_towers = bool(data.get("crop_towers", True))
    velvet_cleanup = bool(data.get("velvet_cleanup", True))
    try:
        res = ingest_studio_shoot(
            shoot,
            target_id=target_id,
            crop_towers=crop_towers,
            velvet_cleanup=velvet_cleanup,
            archive_raw=True,
        )
        # Also mark target as shot_emberstage + printed in pipeline_state.json
        st = load_state()
        cur = st.setdefault("models", {}).setdefault(str(res["target_id"]), {})
        cur["printed"] = True
        cur["shot_emberstage"] = True
        save_state(st)
        return jsonify({"ok": True, "result": res})
    except Exception as e:
        return jsonify({"error": str(e)}), 400


@app.route("/api/ig/mark-posted", methods=["POST"])
def api_ig_mark_posted():
    data = request.json or {}
    folder = str(data.get("folder") or "")
    platforms = str(data.get("platforms") or "ig")
    m = re.match(r"^Batch_(\d+)_", folder)
    if not m:
        return jsonify({"error": "Invalid batch folder"}), 400
    try:
        mark_batch_posted(m.group(1), platforms=platforms)
        return jsonify({"ok": True})
    except Exception as e:
        return jsonify({"error": str(e)}), 400


@app.route("/media/<path:rel_path>")
def serve_media(rel_path: str):
    target = (DRIVE_ROOT / Path(rel_path)).resolve()
    root_res = DRIVE_ROOT.resolve()
    if (root_res not in target.parents and target != root_res) or not target.is_file():
        abort(404)
    return send_file(str(target))


INDEX_HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>@CosplayDad3D — Desktop Pipeline Command Center</title>
  <style>
    :root {
      --bg: #090d16;
      --panel: #111827;
      --card: #162032;
      --border: #26354d;
      --text: #f1f5f9;
      --muted: #94a3b8;
      --accent: #38bdf8;
      --amber: #f59e0b;
      --green: #10b981;
      --purple: #a855f7;
      --rose: #f43f5e;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0; font-family: Inter, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      background: var(--bg); color: var(--text);
    }
    header {
      position: sticky; top: 0; z-index: 50;
      background: rgba(9, 13, 22, 0.92); backdrop-filter: blur(12px);
      border-bottom: 1px solid var(--border); padding: 14px 24px;
      display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 14px;
    }
    .brand { display: flex; align-items: center; gap: 12px; font-weight: 800; font-size: 1.2rem; }
    .brand span.hl { color: var(--accent); }
    .nav-tabs { display: flex; gap: 8px; flex-wrap: wrap; }
    .tab-btn {
      background: var(--panel); color: var(--muted); border: 1px solid var(--border);
      padding: 9px 15px; border-radius: 9px; cursor: pointer; font-weight: 700; font-size: 0.9rem;
    }
    .tab-btn.active { background: var(--accent); color: #06121e; border-color: var(--accent); }
    .container { max-width: 1640px; margin: 0 auto; padding: 20px 24px 60px; }

    .kpi-row {
      display: grid; grid-template-columns: repeat(auto-fit, minmax(195px, 1fr));
      gap: 12px; margin-bottom: 18px;
    }
    .kpi {
      background: var(--panel); border: 1px solid var(--border); border-radius: 12px;
      padding: 14px 16px; cursor: pointer; transition: border-color 0.15s, transform 0.12s;
    }
    .kpi:hover { border-color: var(--accent); transform: translateY(-1px); }
    .kpi.active { border-color: var(--accent); box-shadow: 0 0 0 1px var(--accent); }
    .kpi .num { font-size: 1.75rem; font-weight: 900; line-height: 1.1; }
    .kpi .lbl { font-size: 0.8rem; color: var(--muted); margin-top: 4px; font-weight: 600; }

    .toolbar {
      display: flex; flex-wrap: wrap; gap: 10px; align-items: center; justify-content: space-between;
      margin-bottom: 18px; background: var(--panel); padding: 12px 16px; border-radius: 12px; border: 1px solid var(--border);
    }
    input[type="search"], select {
      background: var(--bg); color: var(--text); border: 1px solid var(--border);
      padding: 9px 13px; border-radius: 8px; font-size: 0.9rem; min-width: 260px;
    }

    .grid {
      display: grid; grid-template-columns: repeat(auto-fill, minmax(340px, 1fr)); gap: 16px;
    }
    .card {
      background: var(--card); border: 1px solid var(--border); border-radius: 14px;
      overflow: hidden; display: flex; flex-direction: column;
    }
    .card-thumb {
      height: 210px; background: #070a12; position: relative; overflow: hidden;
      display: flex; align-items: center; justify-content: center;
    }
    .card-thumb img { width: 100%; height: 100%; object-fit: cover; }
    .badges-top {
      position: absolute; top: 9px; left: 9px; right: 9px;
      display: flex; justify-content: space-between; gap: 6px; pointer-events: none;
    }
    .badge {
      padding: 4px 8px; border-radius: 6px; font-size: 0.72rem; font-weight: 800;
      background: rgba(9, 13, 22, 0.86); border: 1px solid var(--border);
    }
    .badge.al { color: #fbbf24; border-color: #f59e0b; }
    .badge.ready { color: #34d399; border-color: #10b981; }
    .badge.yard5 { color: #38bdf8; border-color: #38bdf8; }
    .badge.wave1 { color: #c084fc; border-color: #a855f7; }
    .card-body { padding: 14px 16px; display: flex; flex-direction: column; gap: 10px; flex: 1; }
    .card-title { font-size: 1rem; font-weight: 800; margin: 0; line-height: 1.3; }
    .spec-strip { display: flex; flex-wrap: wrap; gap: 6px; font-size: 0.75rem; color: var(--muted); }
    .spec-chip { background: rgba(255,255,255,0.05); padding: 3px 8px; border-radius: 5px; }
    .spec-chip.ok { color: #6ee7b7; background: rgba(16,185,129,0.14); }
    .spec-chip.miss { color: #fda4af; background: rgba(244,63,94,0.13); }

    .toggles {
      display: grid; grid-template-columns: repeat(2, 1fr); gap: 6px;
      padding: 8px 10px; background: rgba(0,0,0,0.22); border-radius: 8px; font-size: 0.8rem;
    }
    .toggles label { display: flex; align-items: center; gap: 6px; cursor: pointer; user-select: none; }
    .btn-row { display: flex; flex-wrap: wrap; gap: 6px; margin-top: auto; }
    .btn {
      background: var(--panel); color: var(--text); border: 1px solid var(--border);
      padding: 7px 10px; border-radius: 7px; font-size: 0.78rem; font-weight: 700; cursor: pointer;
    }
    .btn:hover { border-color: var(--accent); color: var(--accent); }
    .btn.primary { background: var(--accent); color: #06121e; border-color: var(--accent); }
    .btn.green { background: var(--green); color: #051b12; border-color: var(--green); }
    .toast {
      position: fixed; bottom: 22px; right: 22px; background: #0f172a; color: #38bdf8;
      border: 1px solid #38bdf8; padding: 11px 18px; border-radius: 10px; font-weight: 700;
      display: none; z-index: 200; box-shadow: 0 10px 28px rgba(0,0,0,0.5);
    }
  </style>
</head>
<body>
  <header>
    <div class="brand">
      <span>🛡️ @CosplayDad<span class="hl">3D</span> Desktop Command Center</span>
      <span style="font-size:0.78rem;color:var(--muted);font-weight:600;" id="driveLabel"></span>
    </div>
    <div class="nav-tabs">
      <button class="tab-btn active" onclick="switchTab('mw')" id="tab-mw">🚀 MakerWorld 2-Wave Funnel</button>
      <button class="tab-btn" onclick="switchTab('studio')" id="tab-studio">💡 EmberStage Inbox</button>
      <button class="tab-btn" onclick="switchTab('ig')" id="tab-ig">📸 Instagram Queue</button>
      <a class="tab-btn" href="https://cosplaydad3d.web.app" target="_blank" style="text-decoration:none;">💬 Live Support Forum ↗</a>
    </div>
  </header>

  <div class="container">
    <div id="view-mw">
      <div class="kpi-row" id="mwKpis"></div>
      <div class="toolbar">
        <div style="display:flex;gap:10px;flex-wrap:wrap;align-items:center;">
          <input type="search" id="mwSearch" placeholder="Search MW_60, Lantern, Bracer, Pauldron, Plinth..." oninput="renderMw()" />
          <span style="font-size:0.82rem;color:var(--muted);">
            <b>2-Wave Tip:</b> Shoot raw unpainted prints on EmberStage (Wave 1) &amp; publish first; star only your top favorites for Wave 2 painting!
          </span>
        </div>
        <button class="btn" onclick="openFolder('04_MakerWorld_Models')">📂 Open 04_MakerWorld_Models</button>
      </div>
      <div class="grid" id="mwGrid"></div>
    </div>

    <div id="view-studio" style="display:none;">
      <div class="toolbar">
        <div>
          <b>💡 EmberStage Live Captures in 01_Inbox_Drop</b>
          <span style="color:var(--muted);font-size:0.85rem;margin-left:10px;">Auto-crops desktop towers using manifest ROI + removes dark velvet dust specks</span>
        </div>
        <button class="btn" onclick="openFolder('01_Inbox_Drop')">📂 Open 01_Inbox_Drop</button>
      </div>
      <div class="grid" id="studioGrid"></div>
    </div>

    <div id="view-ig" style="display:none;">
      <div class="toolbar">
        <div>
          <b id="igHeaderCount">📸 Active Instagram Batches</b>
          <span style="color:var(--muted);font-size:0.85rem;margin-left:10px;" id="igArchivedNote"></span>
        </div>
        <button class="btn" onclick="openFolder('02_Ready_To_Post')">📂 Open 02_Ready_To_Post</button>
      </div>
      <div class="grid" id="igGrid"></div>
    </div>
  </div>

  <div class="toast" id="toast"></div>

  <script>
    let STATE = { models: [], studio_shoots: [], ig_batches: [], targets: [] };
    let activeFilter = "all";

    function toast(msg) {
      const el = document.getElementById("toast");
      el.textContent = msg;
      el.style.display = "block";
      clearTimeout(window._tTimer);
      window._tTimer = setTimeout(() => { el.style.display = "none"; }, 2400);
    }

    async function loadAll() {
      const r = await fetch("/api/overview");
      STATE = await r.json();
      document.getElementById("driveLabel").textContent = STATE.drive_root;
      document.getElementById("tab-studio").textContent = `💡 EmberStage Inbox (${STATE.studio_shoots.length})`;
      document.getElementById("tab-ig").textContent = `📸 Instagram Queue (${STATE.ig_batches.length})`;
      renderKpis();
      renderMw();
      renderStudio();
      renderIg();
    }

    function switchTab(t) {
      for (const k of ["mw", "studio", "ig"]) {
        document.getElementById("view-" + k).style.display = (k === t) ? "block" : "none";
        document.getElementById("tab-" + k).classList.toggle("active", k === t);
      }
    }

    function setFilter(f) {
      activeFilter = f;
      renderKpis();
      renderMw();
    }

    function renderKpis() {
      const m = STATE.models;
      const counts = {
        all: m.length,
        five_yard_line: m.filter(x => x.stage === "five_yard_line").length,
        needs_emberstage: m.filter(x => x.stage === "needs_emberstage").length,
        ready_to_upload: m.filter(x => x.has_mw_ready && !x.published_mw).length,
        published: m.filter(x => x.published_mw).length,
        paint_queue: m.filter(x => x.paint_queue && !x.painted).length,
      };
      const cards = [
        ["all", counts.all, "All Models & Suites", "#f1f5f9"],
        ["five_yard_line", counts.five_yard_line, "🎯 5-Yard Line (Has STL+Photo, Needs .3MF)", "#38bdf8"],
        ["needs_emberstage", counts.needs_emberstage, "📸 Wave 1: Needs EmberStage Shoot", "#c084fc"],
        ["ready_to_upload", counts.ready_to_upload, "📦 MakerWorld_Ready Built", "#34d399"],
        ["paint_queue", counts.paint_queue, "🎨 Wave 2: Hero Paint Queue", "#f59e0b"],
        ["published", counts.published, "✅ Published on MakerWorld", "#10b981"],
      ];
      document.getElementById("mwKpis").innerHTML = cards.map(([k, num, lbl, col]) => `
        <div class="kpi ${activeFilter === k ? 'active' : ''}" onclick="setFilter('${k}')">
          <div class="num" style="color:${col}">${num}</div>
          <div class="lbl">${lbl}</div>
        </div>
      `).join("");
    }

    async function toggleModel(id, field, val) {
      await fetch("/api/model/update", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ id, [field]: val })
      });
      await loadAll();
      toast(`Saved ${id} (${field})`);
    }

    async function openFolder(rel_path) {
      const r = await fetch("/api/open-folder", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ rel_path })
      });
      const d = await r.json();
      if (d.ok) toast("Opened folder in Explorer");
      else toast(d.error || "Could not open folder");
    }

    function copyText(txt, label) {
      navigator.clipboard.writeText(txt || "");
      toast(`Copied ${label}!`);
    }

    function renderMw() {
      const q = (document.getElementById("mwSearch").value || "").toLowerCase().trim();
      const list = STATE.models.filter(x => {
        if (activeFilter === "five_yard_line" && x.stage !== "five_yard_line") return false;
        if (activeFilter === "needs_emberstage" && x.stage !== "needs_emberstage") return false;
        if (activeFilter === "ready_to_upload" && !(x.has_mw_ready && !x.published_mw)) return false;
        if (activeFilter === "published" && !x.published_mw) return false;
        if (activeFilter === "paint_queue" && !(x.paint_queue && !x.painted)) return false;
        if (q && !(`${x.id} ${x.title} ${x.category}`).toLowerCase().includes(q)) return false;
        return true;
      });

      document.getElementById("mwGrid").innerHTML = list.map(x => {
        const imgHtml = x.thumb
          ? `<img src="/media/${encodeURI(x.thumb)}" loading="lazy" />`
          : `<span style="color:var(--muted);font-size:0.85rem;">No preview yet</span>`;
        let stageBadge = `<span class="badge">${x.code}</span>`;
        if (x.stage === "five_yard_line") stageBadge = `<span class="badge yard5">🎯 5-Yard Line</span>`;
        else if (x.stage === "needs_emberstage") stageBadge = `<span class="badge wave1">📸 Needs Shoot</span>`;
        else if (x.has_mw_ready) stageBadge = `<span class="badge ready">📦 MW_Ready</span>`;

        const safeTitle = encodeURIComponent(x.copy_title || "");
        const safeTags = encodeURIComponent(x.copy_tags || "");
        const safeDesc = encodeURIComponent(x.copy_desc || "");

        return `
        <div class="card">
          <div class="card-thumb">
            ${imgHtml}
            <div class="badges-top">
              ${stageBadge}
              ${x.locked_al ? '<span class="badge al">🔒 AL Locked Mesh</span>' : ''}
            </div>
          </div>
          <div class="card-body">
            <h3 class="card-title">${x.code} • ${x.title}</h3>
            <div class="spec-strip">
              <span class="spec-chip ${x.stl_count ? 'ok' : 'miss'}">STL: ${x.stl_count}</span>
              <span class="spec-chip ${x.real_photo_count ? 'ok' : 'miss'}">Photos: ${x.real_photo_count}</span>
              <span class="spec-chip ${x.profile_3mf_count ? 'ok' : 'miss'}">.3MF: ${x.profile_3mf_count}</span>
              <span class="spec-chip ${x.has_mw_ready ? 'ok' : ''}">${x.has_mw_ready ? '✅ Ready Pkg' : 'No Ready Pkg'}</span>
            </div>
            <div class="toggles">
              <label><input type="checkbox" ${x.printed ? 'checked' : ''} onchange="toggleModel('${x.id}','printed',this.checked)" /> 🖨️ Printed</label>
              <label><input type="checkbox" ${x.shot_emberstage ? 'checked' : ''} onchange="toggleModel('${x.id}','shot_emberstage',this.checked)" /> 💡 Shot on Rig</label>
              <label><input type="checkbox" ${x.paint_queue ? 'checked' : ''} onchange="toggleModel('${x.id}','paint_queue',this.checked)" /> 🎨 Wave 2 Paint</label>
              <label><input type="checkbox" ${x.published_mw ? 'checked' : ''} onchange="toggleModel('${x.id}','published_mw',this.checked)" /> 🚀 Live on MW</label>
            </div>
            <div class="btn-row">
              <button class="btn primary" onclick="openFolder('${x.rel_dir}')">📂 Folder</button>
              ${x.has_mw_ready ? `<button class="btn green" onclick="openFolder('${x.rel_dir}/MakerWorld_Ready')">📦 Upload Kit</button>` : `<button class="btn" onclick="openFolder('${x.rel_dir}/05_Final_STL_Under500k')">🧱 STLs</button>`}
              <button class="btn" onclick="copyText(decodeURIComponent('${safeTitle}'),'Title')">📋 Title</button>
              ${x.copy_desc ? `<button class="btn" onclick="copyText(decodeURIComponent('${safeDesc}'),'Description')">📋 Desc</button>` : ''}
            </div>
          </div>
        </div>`;
      }).join("");
    }

    async function ingestShoot(folder, selectId) {
      const target_id = document.getElementById(selectId).value;
      toast("Polishing & routing EmberStage shoot...");
      const r = await fetch("/api/studio/ingest", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ shoot: folder, target_id, crop_towers: true, velvet_cleanup: true })
      });
      const d = await r.json();
      if (d.ok) {
        toast(`Routed to ${d.result.target_id}!`);
        await loadAll();
      } else {
        toast(d.error || "Ingest failed");
      }
    }

    function renderStudio() {
      if (!STATE.studio_shoots.length) {
        document.getElementById("studioGrid").innerHTML = `<div style="color:var(--muted);padding:24px;">No waiting Studio_* shoots in 01_Inbox_Drop. Snap a set on the Pi 5 console!</div>`;
        return;
      }
      document.getElementById("studioGrid").innerHTML = STATE.studio_shoots.map((s, idx) => {
        const thumb = s.images.length ? `/media/${encodeURI('01_Inbox_Drop/' + s.folder + '/' + s.images[0])}` : "";
        const sugId = s.suggested_target ? s.suggested_target.id : "";
        const opts = STATE.targets.map(t => `<option value="${t.id}" ${t.id === sugId ? 'selected' : ''}>${t.code} — ${t.title}</option>`).join("");
        return `
        <div class="card">
          <div class="card-thumb">${thumb ? `<img src="${thumb}" />` : ''}</div>
          <div class="card-body">
            <h3 class="card-title">${s.subject_tag}</h3>
            <div class="spec-strip">
              <span class="spec-chip">${s.images.length} files</span>
              <span class="spec-chip">Luma: ${s.subject_luma}</span>
              <span class="spec-chip">Glare: ${s.glare_pct}%</span>
              ${s.prop_color ? `<span class="spec-chip">${s.prop_color}</span>` : ''}
            </div>
            <select id="sel_${idx}" style="width:100%;min-width:0;">${opts}</select>
            <div class="btn-row">
              <button class="btn green" onclick="ingestShoot('${s.folder}', 'sel_${idx}')">✨ Polish &amp; Route to Model</button>
              <button class="btn" onclick="openFolder('01_Inbox_Drop/${s.folder}')">📂 Raw</button>
            </div>
          </div>
        </div>`;
      }).join("");
    }

    async function markBatch(folder, platforms) {
      const r = await fetch("/api/ig/mark-posted", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ folder, platforms })
      });
      const d = await r.json();
      if (d.ok) {
        toast(`Archived ${folder}!`);
        await loadAll();
      } else {
        toast(d.error || "Error archiving batch");
      }
    }

    function renderIg() {
      document.getElementById("igHeaderCount").textContent = `📸 Active Instagram Queue (${STATE.ig_batches.length} Ready)`;
      document.getElementById("igArchivedNote").textContent = `• ${STATE.archived_ig_count} batches in 03_Posted_Archive`;
      document.getElementById("igGrid").innerHTML = STATE.ig_batches.map(b => {
        const safeCap = encodeURIComponent(b.caption || "");
        return `
        <div class="card">
          <div class="card-thumb">
            ${b.hero_thumb ? `<img src="/media/${encodeURI(b.hero_thumb)}" loading="lazy" />` : ''}
            <div class="badges-top"><span class="badge">${b.slide_count} slides</span></div>
          </div>
          <div class="card-body">
            <h3 class="card-title">${b.title}</h3>
            <p style="font-size:0.8rem;color:var(--muted);margin:0;display:-webkit-box;-webkit-line-clamp:3;-webkit-box-orient:vertical;overflow:hidden;">${b.caption || ''}</p>
            <div class="btn-row">
              <button class="btn primary" onclick="openFolder('${b.rel_ig_dir}')">📂 IG Slides</button>
              <button class="btn" onclick="copyText(decodeURIComponent('${safeCap}'),'IG Caption')">📋 Copy Caption</button>
              <button class="btn green" onclick="markBatch('${b.folder}','ig')">✅ Posted IG</button>
              <button class="btn green" onclick="markBatch('${b.folder}','both')">🚀 Posted Both</button>
            </div>
          </div>
        </div>`;
      }).join("");
    }

    loadAll();
  </script>
</body>
</html>
"""


@app.route("/")
def index():
    return Response(INDEX_HTML, mimetype="text/html")


if __name__ == "__main__":
    port = int(os.environ.get("COSPLAYDAD_HUB_PORT", "5055"))
    print(f"============================================================")
    print(f"  @CosplayDad3D Desktop Command Center")
    print(f"  URL: http://127.0.0.1:{port}")
    print(f"  Drive Root: {DRIVE_ROOT}")
    print(f"============================================================")
    app.run(host="127.0.0.1", port=port, debug=False)
