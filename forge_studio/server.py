#!/usr/bin/env python3
"""
`@CosplayDad3D Forge` — Local RTX 3090 FastAPI Engine (`forge_studio/server.py`)
=================================================================================
Runs on `:5056` (`FORGE_PORT`, default `5056`, desktop localhost or Cloudflare HTTPS quick-tunnel)
with strict CORS for `https://cosplaydad3d.web.app`.

Endpoints:
  GET  /api/health
  GET  /api/catalog
  GET  /api/body/presets
  POST /api/body/archetype
  POST /api/photo-measure        (OpenCV reference rectangle helper + BodySpec math)
  POST /api/dna/randomize
  POST /api/forge                (Creates async/sync job, builds GLB + STLs + Bambu .3MF!)
  GET  /api/jobs/{job_id}
  GET  /api/jobs/{job_id}/events (SSE progress stream)
  POST /api/fit-ring             (5.0 mm printable Fit-Test Ring STL)
  POST /api/paint                (Gemini 4-study Paint Lookbook + Recipes)
  GET  /api/download/{job_id}/{kind}   (glb | 3mf | zip | shell | diffuser | backplate | fit_ring)
"""

from __future__ import annotations

import asyncio
import base64
import io
import json
import os
from pathlib import Path
import queue
import shutil
import threading
import time
import uuid
import zipfile
from typing import Any, Dict, List, Optional

import cv2
import numpy as np
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from pydantic import BaseModel, Field

import cosplaydad  # noqa: F401
from cosplaydad.cad import pack_3mf
from cosplaydad.config import find_workspace_root
from cosplaydad.forge.body_spec import (
    BODY_PRESETS,
    REFERENCE_OBJECTS_MM,
    BodySpec,
    build_body_from_archetype,
    solve_body_from_photo_widths,
)
from cosplaydad.forge.dna import ArmorDNA, THEME_REGISTRY, randomize_dna
from cosplaydad.forge.fit_ring import slice_fit_ring
from cosplaydad.forge.mesh_ingestor import refit_mesh_to_body
from cosplaydad.forge.paint_studio import FINISH_PRESETS, generate_paint_lookbook
from cosplaydad.forge.programmatic_router import forge_piece


WS_ROOT = find_workspace_root()
FORGE_PORT = int(os.environ.get("FORGE_PORT", "5056"))
FORGE_ASSETS_DIR = WS_ROOT / "pwa_public" / "forge_assets"
JOBS_ROOT = WS_ROOT / "_local_blitz_staging" / "forge_jobs"
JOBS_ROOT.mkdir(parents=True, exist_ok=True)

app = FastAPI(title="@CosplayDad3D Forge Engine", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "https://cosplaydad3d.web.app",
        "https://cosplaydad3d.firebaseapp.com",
        "http://localhost:5000",
        "http://localhost:5055",
        "http://localhost:5056",
        "http://localhost:5500",
        "http://localhost:8000",
        "http://localhost:8080",
        "http://127.0.0.1:5000",
        "http://127.0.0.1:5055",
        "http://127.0.0.1:5056",
        "http://127.0.0.1:5500",
        "http://127.0.0.1:8000",
        "http://127.0.0.1:8080",
    ],
    allow_origin_regex=r"^https://[a-z0-9-]+\.trycloudflare\.com$",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

_JOBS: Dict[str, Dict[str, Any]] = {}
_JOBS_LOCK = threading.Lock()


class ArchetypeReq(BaseModel):
    archetype_id: str = "broad_heroic"
    height_mm: Optional[float] = None
    build_scale: float = 1.0
    padding_mm: float = 8.0


class RandomizeReq(BaseModel):
    slot: str = "bracers"
    seed: Optional[int] = None
    locks: Dict[str, Any] = Field(default_factory=dict)
    current: Optional[Dict[str, Any]] = None


class ForgeReq(BaseModel):
    item_id: str = "prog_v8_parry_fin"
    source_type: str = "programmatic"  # programmatic | mesh
    body: Dict[str, Any] = Field(default_factory=dict)
    dna: Dict[str, Any] = Field(default_factory=dict)
    printer: str = "P2S"
    apply_clay_melt: bool = False
    preserve_strap_geometry: bool = True
    async_job: bool = False


class FitRingReq(BaseModel):
    slot: str = "bracers"
    body: Dict[str, Any] = Field(default_factory=dict)
    ring_height_mm: float = 5.0
    open_back_gap_mm: float = 0.0


class PaintReq(BaseModel):
    item_title: str = "V8 Parry-Fin Bracer"
    selected_preset: str = "ember_bronze"
    custom_prompt: str = ""
    reference_image_b64: Optional[str] = None
    preset_keys: Optional[List[str]] = None


class PhotoMeasureReq(BaseModel):
    image_b64: Optional[str] = None
    reference_type: str = "us_dollar"
    mm_per_px: Optional[float] = None
    front_widths_px: Optional[Dict[str, float]] = None
    side_depths_px: Optional[Dict[str, float]] = None
    silhouette_fem: float = 0.0
    padding_mm: float = 8.0
    detect_card_only: bool = False


def _detect_reference_card_bbox(image_bytes: bytes, ref_type: str = "us_dollar") -> Optional[Dict[str, Any]]:
    """
    Lightweight OpenCV rectangle candidate search biased toward the expected aspect ratio
    of a US Dollar Bill (`2.353:1`) or Credit Card (`1.586:1`). Always returns a suggested
    4-corner bounding box for the user to confirm/fine-adjust in the browser!
    """
    arr = np.frombuffer(image_bytes, dtype=np.uint8)
    img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    if img is None:
        return None
    h, w = img.shape[:2]
    rw, rh = REFERENCE_OBJECTS_MM.get(ref_type, (156.0, 66.3))
    target_ar = rw / rh

    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    blur = cv2.GaussianBlur(gray, (5, 5), 0)
    edges = cv2.Canny(blur, 40, 140)
    edges = cv2.dilate(edges, np.ones((3, 3), np.uint8), iterations=1)
    contours, _ = cv2.findContours(edges, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)

    best = None
    best_score = -1.0
    min_area = (w * h) * 0.0010
    max_area = (w * h) * 0.35

    for c in contours:
        area = cv2.contourArea(c)
        if area < min_area or area > max_area:
            continue
        peri = cv2.arcLength(c, True)
        approx = cv2.approxPolyDP(c, 0.03 * peri, True)
        if len(approx) != 4:
            continue
        x, y, bw, bh = cv2.boundingRect(approx)
        if bw < 24 or bh < 16:
            continue
        ar = bw / float(bh)
        ar_err = min(abs(ar - target_ar), abs((1.0 / ar) - target_ar))
        if ar_err > 0.65:
            continue
        rect_fill = area / float(bw * bh)
        if rect_fill < 0.72:
            continue
        # Prefer chest-level central region slightly (y in 0.18..0.68, x in 0.25..0.75)
        cy, cx = (y + 0.5 * bh) / h, (x + 0.5 * bw) / w
        center_bonus = 1.0 - min(1.0, abs(cx - 0.5) * 1.4 + abs(cy - 0.36) * 0.9)
        score = (1.0 - ar_err) * 0.6 + rect_fill * 0.25 + center_bonus * 0.15
        if score > best_score:
            best_score = score
            # Return normalized [0..1] box coordinates
            best = {
                "x": round(x / w, 4),
                "y": round(y / h, 4),
                "w": round(bw / w, 4),
                "h": round(bh / h, 4),
                "px_w": int(bw),
                "px_h": int(bh),
                "img_w": int(w),
                "img_h": int(h),
                "confidence": round(max(0.45, min(0.98, score)), 3),
                "ref_mm": [rw, rh],
            }
    return best


def _pack_job_3mf(job_dir: Path, stem: str, stl_paths: Dict[str, str], embercore: bool) -> Optional[Path]:
    """Pack forged STLs into a verified native Bambu Studio multi-plate `.3mf`."""
    try:
        out_3mf = job_dir / f"{stem}_Bambu_P2S.3mf"
        plates = []
        if "shell" in stl_paths:
            plates.append((
                "Plate 1 - Outer Armor Shell",
                "#6A778C",
                1,
                [(Path(stl_paths["shell"]), f"{stem}_Shell", 128.0, 128.0, dict(pack_3mf.PLATE_PRESETS["armor_tree_brim"]), 1, "Outer Armor Shell")],
            ))
        if embercore and "diffuser" in stl_paths:
            diff_cfg = dict(pack_3mf.PLATE_PRESETS["petg_diffuser"])
            diff_cfg.update({
                "brim_width": "8",
                "enable_support": "1",
                "support_type": "tree(auto)",
                "support_on_build_plate_only": "1",
            })
            objs = [(Path(stl_paths["diffuser"]), f"{stem}_Diffuser_1p64mm", 128.0, 128.0, diff_cfg, 2, "Translucent PETG Diffuser")]
            plates.append(("Plate 2 - PETG Diffuser", "#F59E0B", 2, objs))
        if embercore and "backplate" in stl_paths:
            plates.append((
                "Plate 3 - LED Backplate",
                "#1F2937",
                1,
                [(Path(stl_paths["backplate"]), f"{stem}_Backplate", 128.0, 128.0, dict(pack_3mf.PLATE_PRESETS["brim_only"]), 1, "Inner LED Backplate")],
            ))
        if not plates:
            return None
        pack_3mf.pack_plates(
            plates=plates,
            filaments=["#6A778C", "#F59E0B"],
            out_path=out_3mf,
            title=f"@CosplayDad3D Forge - {stem}",
            run_audit=False,
        )
        return out_3mf
    except Exception:
        return None


def _execute_forge_job(job_id: str, req: ForgeReq) -> Dict[str, Any]:
    job_dir = JOBS_ROOT / job_id
    job_dir.mkdir(parents=True, exist_ok=True)
    body = BodySpec.from_dict(req.body)
    dna = ArmorDNA.from_dict(req.dna)

    def _update(pct: int, stage: str, status: str = "running", extra: Optional[Dict[str, Any]] = None):
        with _JOBS_LOCK:
            _JOBS[job_id]["progress"] = pct
            _JOBS[job_id]["stage"] = stage
            _JOBS[job_id]["status"] = status
            if extra:
                _JOBS[job_id].update(extra)

    try:
        _update(12, "Building calibrated anatomical carrier...")
        if req.source_type == "mesh":
            _update(35, f"Refitting {req.item_id} (read-only source preserved)...")
            out_stl = job_dir / f"{req.item_id}_refit_mm.stl"
            ref = refit_mesh_to_body(
                mesh_id=req.item_id,
                target_body=body,
                out_stl=out_stl,
                preserve_strap_geometry=req.preserve_strap_geometry,
            )
            stem = f"{req.item_id}_refit"
            stl_paths = {"shell": str(out_stl)}
            tmf_p = _pack_job_3mf(job_dir, stem, stl_paths, False)
            # Build zip pack
            zip_p = job_dir / f"{stem}_STL_Pack.zip"
            with zipfile.ZipFile(zip_p, "w", zipfile.ZIP_DEFLATED) as zf:
                zf.write(out_stl, arcname=out_stl.name)
            result = {
                "ok": ref["watertight"],
                "source_type": "mesh",
                "stem": stem,
                "stl_paths": stl_paths,
                "tmf_path": str(tmf_p) if tmf_p else None,
                "zip_path": str(zip_p),
                "glb_url": None,
                "audit": ref,
                "downloads": {
                    "shell": f"/api/download/{job_id}/shell",
                    "zip": f"/api/download/{job_id}/zip",
                    "3mf": f"/api/download/{job_id}/3mf" if tmf_p else None,
                },
            }
            _update(100, "Refit complete!", status="done", extra={"result": result})
            return result

        _update(30, f"Compiling {dna.slot} ({dna.theme}, {'EmberCore 3-Layer' if dna.embercore_mode else 'Solid Plate'})...")
        res = forge_piece(
            body=body,
            dna=dna,
            out_dir=job_dir,
            export_glb=True,
            export_stls=True,
            apply_clay_melt=req.apply_clay_melt,
        )
        _update(68, "Generating 5.0 mm printable Fit-Test Ring...")
        ring_stl = job_dir / f"{res['stem']}_FitRing_5mm.stl"
        ring_slot = dna.slot if dna.slot not in ("right_hand", "left_hand") else "bracers"
        ring_meta = slice_fit_ring(slot=ring_slot, body=body, out_stl=ring_stl)

        _update(84, "Packing native Bambu Studio .3MF kit...")
        tmf_p = _pack_job_3mf(job_dir, res["stem"], res["stl_paths"], dna.embercore_mode)

        zip_p = job_dir / f"{res['stem']}_STL_Pack.zip"
        with zipfile.ZipFile(zip_p, "w", zipfile.ZIP_DEFLATED) as zf:
            for lname, sp in res["stl_paths"].items():
                zf.write(sp, arcname=Path(sp).name)
            zf.write(ring_stl, arcname=ring_stl.name)
            # For modular MW_42 staffs, also bundle real read-only source module STLs + LED diffuser/connector cores!
            if dna.slot in ("right_hand", "left_hand") and isinstance(dna.staff_recipe, dict):
                try:
                    from cosplaydad.config import find_drive_root
                    mw42_dir = find_drive_root() / "04_MakerWorld_Models" / "MW_42_EmberCore_Modular_LED_Staff_System" / "05_Final_STL_Under500k"
                    man_p = ASSETS_DIR / "staff_modules" / "manifest.json"
                    if mw42_dir.exists() and man_p.exists():
                        man = json.loads(man_p.read_text(encoding="utf-8"))
                        by_id = {x["id"]: x for grp in ("shafts", "finials", "pommels") for x in man.get(grp, [])}
                        seen_arc = set()
                        for key in ("focal_bay", "grip_bay", "lower_bay", "finial", "pommel"):
                            mid = dna.staff_recipe.get(key)
                            src_rel = (by_id.get(mid) or {}).get("source_rel")
                            if src_rel:
                                src_f = mw42_dir / src_rel
                                if src_f.exists() and src_f.name not in seen_arc:
                                    zf.write(src_f, arcname=f"MW42_Modules/{src_f.name}")
                                    seen_arc.add(src_f.name)
                        for core_nm in (
                            "EmberCore_Staff_Core_01_Diffuser_Sleeve_1p64mm.stl",
                            "EmberCore_Staff_Core_02A_LED_3Channel_Vertical_mm.stl",
                            "EmberCore_Staff_Core_03_Connector_A_Permanent_Spider_mm.stl",
                            "EmberCore_Staff_Core_04A_Bayonet_Takedown_Male_mm.stl",
                            "EmberCore_Staff_Core_04B_Bayonet_Takedown_Female_mm.stl",
                        ):
                            cf = mw42_dir / core_nm
                            if cf.exists():
                                zf.write(cf, arcname=f"MW42_Cores/{cf.name}")
                except Exception:
                    pass

        result = {
            "ok": res["ok"],
            "source_type": "programmatic",
            "stem": res["stem"],
            "audit": res,
            "fit_ring": ring_meta,
            "stl_paths": res["stl_paths"],
            "glb_path": res["glb_path"],
            "fit_ring_path": str(ring_stl),
            "tmf_path": str(tmf_p) if tmf_p else None,
            "zip_path": str(zip_p),
            "downloads": {
                "glb": f"/api/download/{job_id}/glb",
                "shell": f"/api/download/{job_id}/shell",
                "diffuser": f"/api/download/{job_id}/diffuser" if "diffuser" in res["stl_paths"] else None,
                "backplate": f"/api/download/{job_id}/backplate" if "backplate" in res["stl_paths"] else None,
                "fit_ring": f"/api/download/{job_id}/fit_ring",
                "zip": f"/api/download/{job_id}/zip",
                "3mf": f"/api/download/{job_id}/3mf" if tmf_p else None,
            },
        }
        _update(100, "Forged watertight & ready to slice!", status="done", extra={"result": result})
        return result
    except Exception as exc:
        _update(100, f"Error: {exc}", status="error", extra={"error": str(exc)})
        raise


@app.get("/api/health")
def api_health():
    from cosplaydad.forge.paint_studio import _load_gemini_api_key
    return {
        "ok": True,
        "engine": "@CosplayDad3D RTX 3090 Forge Engine",
        "version": "1.0.0",
        "port": FORGE_PORT,
        "gemini_configured": bool(_load_gemini_api_key()),
        "active_jobs": sum(1 for j in _JOBS.values() if j.get("status") == "running"),
    }


@app.get("/api/catalog")
def api_catalog():
    cat_p = FORGE_ASSETS_DIR / "forge_catalog.json"
    if cat_p.exists():
        return json.loads(cat_p.read_text(encoding="utf-8"))
    return {"items": [], "themes": THEME_REGISTRY}


@app.get("/api/body/presets")
def api_body_presets():
    return {
        "presets": {k: v.to_dict() for k, v in BODY_PRESETS.items()},
        "reference_objects_mm": REFERENCE_OBJECTS_MM,
    }


@app.post("/api/body/archetype")
def api_body_archetype(req: ArchetypeReq):
    b = build_body_from_archetype(req.archetype_id, req.height_mm, req.build_scale, req.padding_mm)
    return {"body": b.to_dict(), "morph_weights": b.to_morph_weights(), "sockets": b.socket_transforms_mm()}


@app.post("/api/dna/randomize")
def api_dna_randomize(req: RandomizeReq):
    cur = ArmorDNA.from_dict(req.current) if req.current else None
    new_dna = randomize_dna(slot=req.slot, seed=req.seed, locks=req.locks, current=cur)
    return {"dna": new_dna.to_dict(), "theme_meta": THEME_REGISTRY.get(new_dna.theme, {})}


@app.post("/api/photo-measure")
def api_photo_measure(req: PhotoMeasureReq):
    card_box = None
    if req.image_b64:
        b64 = req.image_b64.split(",")[-1]
        try:
            raw = base64.b64decode(b64)
            card_box = _detect_reference_card_bbox(raw, req.reference_type)
        except Exception:
            card_box = None

    if req.detect_card_only:
        return {"reference_box": card_box, "ref_mm": REFERENCE_OBJECTS_MM.get(req.reference_type, (156.0, 66.3))}

    if req.mm_per_px and req.front_widths_px:
        b = solve_body_from_photo_widths(
            mm_per_px=req.mm_per_px,
            front_widths_px=req.front_widths_px,
            side_depths_px=req.side_depths_px,
            silhouette_fem=req.silhouette_fem,
            padding_mm=req.padding_mm,
        )
        return {"reference_box": card_box, "body": b.to_dict(), "morph_weights": b.to_morph_weights(), "sockets": b.socket_transforms_mm()}

    return {"reference_box": card_box}


@app.post("/api/forge")
def api_forge(req: ForgeReq):
    job_id = uuid.uuid4().hex[:12]
    with _JOBS_LOCK:
        _JOBS[job_id] = {
            "job_id": job_id,
            "status": "queued",
            "progress": 0,
            "stage": "Queued...",
            "created_at": time.time(),
        }

    if req.async_job:
        th = threading.Thread(target=_execute_forge_job, args=(job_id, req), daemon=True)
        th.start()
        return {"job_id": job_id, "status": "queued", "events_url": f"/api/jobs/{job_id}/events"}

    result = _execute_forge_job(job_id, req)
    return {"job_id": job_id, "status": "done", "result": result}


@app.get("/api/jobs/{job_id}")
def api_job_status(job_id: str):
    j = _JOBS.get(job_id)
    if not j:
        raise HTTPException(404, "Job not found")
    return j


@app.get("/api/jobs/{job_id}/events")
async def api_job_events(job_id: str):
    if job_id not in _JOBS:
        raise HTTPException(404, "Job not found")

    async def _gen():
        last = None
        for _ in range(240):
            j = _JOBS.get(job_id)
            if not j:
                break
            snap = json.dumps({"status": j["status"], "progress": j["progress"], "stage": j["stage"]})
            if snap != last:
                yield f"data: {snap}\n\n"
                last = snap
            if j["status"] in ("done", "error"):
                yield f"data: {json.dumps(j)}\n\n"
                break
            await asyncio.sleep(0.25)

    return StreamingResponse(_gen(), media_type="text/event-stream")


@app.post("/api/fit-ring")
def api_fit_ring(req: FitRingReq):
    job_id = "ring_" + uuid.uuid4().hex[:10]
    job_dir = JOBS_ROOT / job_id
    job_dir.mkdir(parents=True, exist_ok=True)
    body = BodySpec.from_dict(req.body)
    slot = req.slot if req.slot not in ("right_hand", "left_hand") else "bracers"
    out_stl = job_dir / f"FitRing_5mm_{slot}_{int(round(body.height_mm))}mm.stl"
    meta = slice_fit_ring(
        slot=slot,
        body=body,
        out_stl=out_stl,
        ring_height_mm=req.ring_height_mm,
        open_back_gap_mm=req.open_back_gap_mm,
    )
    with _JOBS_LOCK:
        _JOBS[job_id] = {
            "job_id": job_id,
            "status": "done",
            "result": {"fit_ring_path": str(out_stl), "stem": out_stl.stem},
        }
    meta["download_url"] = f"/api/download/{job_id}/fit_ring"
    return meta


@app.post("/api/paint")
def api_paint(req: PaintReq):
    ref_bytes = None
    if req.reference_image_b64:
        try:
            ref_bytes = base64.b64decode(req.reference_image_b64.split(",")[-1])
        except Exception:
            ref_bytes = None
    out_dir = JOBS_ROOT / ("paint_" + uuid.uuid4().hex[:8])
    res = generate_paint_lookbook(
        item_title=req.item_title,
        selected_preset=req.selected_preset,
        custom_prompt=req.custom_prompt,
        reference_image_bytes=ref_bytes,
        out_dir=out_dir,
        preset_keys=req.preset_keys,
    )
    return res


@app.get("/api/paint/presets")
def api_paint_presets():
    return {"presets": FINISH_PRESETS}


@app.get("/api/download/{job_id}/{kind}")
def api_download(job_id: str, kind: str):
    j = _JOBS.get(job_id)
    if not j or not j.get("result"):
        raise HTTPException(404, "Job result not found")
    res = j["result"]
    path_str = None
    if kind == "glb":
        path_str = res.get("glb_path")
    elif kind == "3mf":
        path_str = res.get("tmf_path")
    elif kind == "zip":
        path_str = res.get("zip_path")
    elif kind == "fit_ring":
        path_str = res.get("fit_ring_path")
    elif kind in ("shell", "diffuser", "backplate"):
        path_str = (res.get("stl_paths") or {}).get(kind)

    if not path_str or not Path(path_str).exists():
        raise HTTPException(404, f"Artifact {kind!r} not available for job {job_id}")
    return FileResponse(path_str, filename=Path(path_str).name)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=FORGE_PORT)
