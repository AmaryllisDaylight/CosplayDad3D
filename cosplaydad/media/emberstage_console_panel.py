#!/usr/bin/env python3
"""
EmberStage 5-Angle Capture Gate Console Panel (Flask Blueprint + FastAPI Router)
================================================================================
Provides drop-in server integration for BOTH studio runtimes:
  - **Command Center (`:5055`, Flask):** `create_emberstage_gate_blueprint(...)` / `register_emberstage_gate(app)`
  - **EmberStage Pi 5 (`:8080`, FastAPI):** `create_emberstage_gate_router(...)` / `create_fastapi_app(...)`

Serves the self-contained touch-friendly dark UI (`emberstage_console_ui.html`) and
exposes the live 5-slot checklist API:
  - `GET    /emberstage-gate`                   : Mobile / Pi-5 800x480 dark console UI
  - `GET    /api/emberstage-gate/health`        : Blueprint/router health + schema info
  - `GET    /api/emberstage-gate/slots`         : Canonical 5-slot guided checklist spec
  - `GET    /api/emberstage-gate/state`         : Active session state & gate verdict
  - `POST   /api/emberstage-gate/evaluate`      : Evaluate shoot directory or explicit slot/file list
  - `POST   /api/emberstage-gate/slot/<slot_id>`: Assign/update single slot photo incrementally
  - `DELETE /api/emberstage-gate/slot/<slot_id>`: Clear single slot for reshoot
  - `POST   /api/emberstage-gate/reset`         : Reset session for next model
  - `POST   /api/emberstage-gate/export`        : Export `shoot_gate_report.json` to safe local export dir
  - `GET    /api/emberstage-gate/thumb/<slot_id>`: Serve resized EXIF-upright JPEG thumbnail for a slot
"""

from __future__ import annotations

import argparse
import base64
import io
import os
import re
import threading
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

from PIL import Image, ImageOps

MAX_UPLOAD_BYTES = 25 * 1024 * 1024  # 25 MB per uploaded slot frame

from .emberstage_capture_gate import (
    GATE_SCHEMA_VERSION,
    GUIDED_SLOTS,
    IMAGE_EXTS,
    SLOT_BY_ID,
    SLOT_IDS,
    ShootGateReport,
    build_ingest_manifest,
    evaluate_directory,
    evaluate_shoot,
    export_shoot_gate_report,
)

PANEL_DIR = Path(__file__).resolve().parent
UI_HTML_PATH = PANEL_DIR / "emberstage_console_ui.html"


def load_console_html() -> str:
    """Read the self-contained mobile / Pi-5 dark console HTML."""
    return UI_HTML_PATH.read_text(encoding="utf-8")


def _safe_filename_stem(raw: str) -> str:
    clean = re.sub(r"[^A-Za-z0-9_\-]+", "_", str(raw or "").strip()).strip("_")
    return clean[:64] or "shoot"


class EmberStageGateSession:
    """Thread-safe live booth session holding the 5 guided capture slots and latest gate report."""

    def __init__(
        self,
        *,
        export_dir: Optional[Path | str] = None,
        upload_dir: Optional[Path | str] = None,
        allowed_roots: Optional[Sequence[Path | str]] = None,
    ) -> None:
        self._lock = threading.RLock()
        self.model_id: str = ""
        self.source_dir: str = ""
        self.slot_paths: Dict[str, Path] = {}
        self.last_report: Optional[ShootGateReport] = None
        self.export_dir: Path = Path(export_dir) if export_dir else (PANEL_DIR / "_exports")
        self.upload_dir: Path = Path(upload_dir) if upload_dir else (self.export_dir / "_uploads")
        self.allowed_roots: Optional[List[Path]] = (
            [Path(r).resolve() for r in allowed_roots] if allowed_roots else None
        )

    def _validate_path(self, raw_path: str, *, expect_dir: bool = False) -> Path:
        s = str(raw_path or "").strip()
        if not s or "\x00" in s:
            raise ValueError("Path must be a non-empty valid filesystem path.")
        p = Path(s).resolve()
        if self.allowed_roots is not None:
            if not any(p == root or root in p.parents for root in self.allowed_roots):
                raise PermissionError(f"Path outside allowed roots: {p}")
        if expect_dir:
            if not p.is_dir():
                raise FileNotFoundError(f"Directory not found: {p}")
        else:
            if not p.is_file():
                raise FileNotFoundError(f"Photo file not found: {p}")
            if p.suffix.lower() not in IMAGE_EXTS:
                raise ValueError(f"Unsupported image extension: {p.suffix}")
        return p

    def _recompute_locked(self) -> ShootGateReport:
        items = [
            {"slot_id": sid, "path": str(self.slot_paths[sid])}
            for sid in SLOT_IDS
            if sid in self.slot_paths and self.slot_paths[sid].is_file()
        ]
        rep = evaluate_shoot(items, model_id=self.model_id, source_dir=self.source_dir)
        self.last_report = rep
        return rep

    def get_state(self) -> Dict[str, Any]:
        with self._lock:
            rep = self.last_report
            return {
                "ok": True,
                "schema_version": GATE_SCHEMA_VERSION,
                "model_id": self.model_id,
                "source_dir": self.source_dir,
                "slots_meta": [dict(s) for s in GUIDED_SLOTS],
                "report": rep.to_dict() if rep is not None else None,
            }

    def evaluate_payload(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        if not isinstance(payload, dict):
            raise ValueError("Expected JSON object payload.")

        model_id = str(payload.get("model_id") or "").strip()
        directory = str(payload.get("directory") or "").strip()
        photos_raw = payload.get("photos")

        with self._lock:
            if directory:
                d = self._validate_path(directory, expect_dir=True)
                pattern = str(payload.get("pattern") or "*")
                rep = evaluate_directory(d, model_id=model_id or d.name, pattern=pattern)
                self.model_id = rep.model_id
                self.source_dir = str(d)
                self.slot_paths = {}
                for s in rep.slots:
                    if s.get("photo") and s["photo"].get("path"):
                        self.slot_paths[s["slot_id"]] = Path(s["photo"]["path"])
                self.last_report = rep
                return {"ok": True, "report": rep.to_dict()}

            if isinstance(photos_raw, list) and photos_raw:
                validated: List[Dict[str, Any]] = []
                for entry in photos_raw:
                    if isinstance(entry, str):
                        p = self._validate_path(entry, expect_dir=False)
                        validated.append({"path": str(p)})
                    elif isinstance(entry, dict) and entry.get("path"):
                        p = self._validate_path(str(entry["path"]), expect_dir=False)
                        sid = entry.get("slot_id")
                        if sid is not None and str(sid) not in SLOT_BY_ID:
                            raise ValueError(f"Unknown slot_id: {sid!r}")
                        validated.append({"path": str(p), "slot_id": str(sid) if sid else None})
                    else:
                        raise ValueError("Each photo entry must be a file path or {'path': ..., 'slot_id': ...}.")
                rep = evaluate_shoot(validated, model_id=model_id or self.model_id, source_dir=self.source_dir)
                self.model_id = rep.model_id
                self.slot_paths = {}
                for s in rep.slots:
                    if s.get("photo") and s["photo"].get("path"):
                        self.slot_paths[s["slot_id"]] = Path(s["photo"]["path"])
                self.last_report = rep
                return {"ok": True, "report": rep.to_dict()}

            raise ValueError("Provide either 'directory' or a non-empty 'photos' list.")

    def set_slot(self, slot_id: str, photo_path: str, *, model_id: str = "") -> Dict[str, Any]:
        if slot_id not in SLOT_BY_ID:
            raise ValueError(f"Unknown slot_id: {slot_id!r}. Valid: {list(SLOT_IDS)}")
        p = self._validate_path(photo_path, expect_dir=False)
        with self._lock:
            if model_id.strip():
                self.model_id = model_id.strip()
            self.slot_paths[slot_id] = p
            if not self.source_dir:
                self.source_dir = str(p.parent)
            rep = self._recompute_locked()
            return {"ok": True, "slot_id": slot_id, "report": rep.to_dict()}

    def set_slot_base64(
        self,
        slot_id: str,
        image_base64: str,
        *,
        filename: str = "",
        model_id: str = "",
    ) -> Dict[str, Any]:
        """Accept a base64-encoded image directly from the Pi 5 / mobile browser into a slot."""
        if slot_id not in SLOT_BY_ID:
            raise ValueError(f"Unknown slot_id: {slot_id!r}. Valid: {list(SLOT_IDS)}")
        raw_b64 = str(image_base64 or "").strip()
        if not raw_b64:
            raise ValueError("Empty image_base64 payload.")
        if "," in raw_b64 and raw_b64.lower().startswith("data:"):
            raw_b64 = raw_b64.split(",", 1)[1]
        try:
            raw_bytes = base64.b64decode(raw_b64, validate=True)
        except Exception as exc:
            raise ValueError(f"Invalid base64 image payload: {exc}")
        if not raw_bytes or len(raw_bytes) > MAX_UPLOAD_BYTES:
            raise ValueError(f"Uploaded image size invalid ({len(raw_bytes)} bytes; max {MAX_UPLOAD_BYTES}).")

        # Validate image header safely before writing to staging upload_dir
        try:
            with Image.open(io.BytesIO(raw_bytes)) as chk:
                fmt = (chk.format or "JPEG").upper()
                chk.verify()
        except Exception as exc:
            raise ValueError(f"Uploaded payload is not a valid image: {exc}")

        ext_map = {"JPEG": ".jpg", "PNG": ".png", "WEBP": ".webp"}
        ext = ext_map.get(fmt, ".jpg")
        stem = _safe_filename_stem(Path(filename).stem if filename else f"{slot_id}_upload")
        if "/" in filename or "\\" in filename or ".." in filename or "\x00" in filename:
            raise PermissionError("Upload filename must not contain path separators or traversal.")

        self.upload_dir.mkdir(parents=True, exist_ok=True)
        dst = (self.upload_dir.resolve() / f"{slot_id}_{stem}{ext}").resolve()
        if self.upload_dir.resolve() not in dst.parents:
            raise PermissionError("Upload path escaped safe upload directory.")
        dst.write_bytes(raw_bytes)

        with self._lock:
            if model_id.strip():
                self.model_id = model_id.strip()
            self.slot_paths[slot_id] = dst
            if not self.source_dir:
                self.source_dir = str(self.upload_dir.resolve())
            rep = self._recompute_locked()
            return {"ok": True, "slot_id": slot_id, "saved_file": dst.name, "report": rep.to_dict()}

    def clear_slot(self, slot_id: str) -> Dict[str, Any]:
        if slot_id not in SLOT_BY_ID:
            raise ValueError(f"Unknown slot_id: {slot_id!r}. Valid: {list(SLOT_IDS)}")
        with self._lock:
            self.slot_paths.pop(slot_id, None)
            rep = self._recompute_locked()
            return {"ok": True, "slot_id": slot_id, "report": rep.to_dict()}

    def reset(self) -> Dict[str, Any]:
        with self._lock:
            self.model_id = ""
            self.source_dir = ""
            self.slot_paths.clear()
            self.last_report = None
            return {"ok": True, "report": None, "slots_meta": [dict(s) for s in GUIDED_SLOTS]}

    def export_manifest(self, *, model_id: str = "", filename: str = "") -> Dict[str, Any]:
        with self._lock:
            if self.last_report is None:
                rep = self._recompute_locked()
            else:
                rep = self.last_report
            if model_id.strip():
                rep.model_id = model_id.strip()
                self.model_id = model_id.strip()

            out_name = "shoot_gate_report.json"
            if filename.strip():
                # Strictly single-segment filename — prevent path traversal!
                if "/" in filename or "\\" in filename or ".." in filename or "\x00" in filename:
                    raise PermissionError("Export filename must be a single safe filename without path separators.")
                stem = _safe_filename_stem(Path(filename).stem)
                out_name = f"{stem}.json"

            out_path = (self.export_dir.resolve() / out_name).resolve()
            if self.export_dir.resolve() not in out_path.parents:
                raise PermissionError("Export path escaped safe export directory.")

            export_shoot_gate_report(rep, out_path)
            manifest = build_ingest_manifest(rep)
            return {
                "ok": True,
                "filename": out_path.name,
                "export_path": str(out_path),
                "ready_to_unload": rep.ready_to_unload,
                "manifest": manifest,
            }

    def render_slot_thumbnail_jpeg(self, slot_id: str, max_side: int = 420) -> bytes:
        if slot_id not in SLOT_BY_ID:
            raise ValueError(f"Unknown slot_id: {slot_id!r}")
        with self._lock:
            p = self.slot_paths.get(slot_id)
        if p is None or not p.is_file():
            raise FileNotFoundError(f"No photo assigned to slot {slot_id!r}")
        with Image.open(p) as raw:
            try:
                raw.draft("RGB", (max_side, max_side))
            except Exception:
                pass
            im = ImageOps.exif_transpose(raw).convert("RGB")
            im.thumbnail((max_side, max_side), Image.Resampling.BILINEAR)
            buf = io.BytesIO()
            im.save(buf, format="JPEG", quality=82, optimize=True)
            return buf.getvalue()


# ---------------------------------------------------------------------------
# Flask Blueprint Integration (Command Center :5055)
# ---------------------------------------------------------------------------


def create_emberstage_gate_blueprint(
    session: Optional[EmberStageGateSession] = None,
    *,
    export_dir: Optional[Path | str] = None,
    allowed_roots: Optional[Sequence[Path | str]] = None,
    blueprint_name: str = "emberstage_capture_gate",
):
    """Create a drop-in Flask Blueprint for `cosplaydad/ops/command_center.py`."""
    from flask import Blueprint, Response, jsonify, request

    sess = session or EmberStageGateSession(export_dir=export_dir, allowed_roots=allowed_roots)
    bp = Blueprint(blueprint_name, __name__)

    @bp.route("/emberstage-gate", methods=["GET"])
    def emberstage_gate_ui():
        return Response(load_console_html(), mimetype="text/html")

    @bp.route("/api/emberstage-gate/health", methods=["GET"])
    def api_health():
        return jsonify(
            {
                "ok": True,
                "service": "emberstage_capture_gate",
                "backend": "flask",
                "schema_version": GATE_SCHEMA_VERSION,
                "slots_count": len(GUIDED_SLOTS),
            }
        )

    @bp.route("/api/emberstage-gate/slots", methods=["GET"])
    def api_slots():
        return jsonify({"ok": True, "slots": [dict(s) for s in GUIDED_SLOTS]})

    @bp.route("/api/emberstage-gate/state", methods=["GET"])
    def api_state():
        return jsonify(sess.get_state())

    @bp.route("/api/emberstage-gate/evaluate", methods=["POST"])
    def api_evaluate():
        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            return jsonify({"ok": False, "error": "Expected JSON request body."}), 400
        try:
            return jsonify(sess.evaluate_payload(data)), 200
        except PermissionError as exc:
            return jsonify({"ok": False, "error": str(exc)}), 403
        except FileNotFoundError as exc:
            return jsonify({"ok": False, "error": str(exc)}), 404
        except ValueError as exc:
            return jsonify({"ok": False, "error": str(exc)}), 400

    @bp.route("/api/emberstage-gate/slot/<slot_id>", methods=["POST"])
    def api_set_slot(slot_id: str):
        data = request.get_json(silent=True)
        if not isinstance(data, dict) or (not data.get("path") and not data.get("image_base64")):
            return jsonify({"ok": False, "error": "Expected JSON body with 'path' or 'image_base64'."}), 400
        try:
            if data.get("image_base64"):
                res = sess.set_slot_base64(
                    slot_id,
                    str(data["image_base64"]),
                    filename=str(data.get("filename") or ""),
                    model_id=str(data.get("model_id") or ""),
                )
            else:
                res = sess.set_slot(slot_id, str(data["path"]), model_id=str(data.get("model_id") or ""))
            return jsonify(res), 200
        except PermissionError as exc:
            return jsonify({"ok": False, "error": str(exc)}), 403
        except FileNotFoundError as exc:
            return jsonify({"ok": False, "error": str(exc)}), 404
        except ValueError as exc:
            return jsonify({"ok": False, "error": str(exc)}), 400

    @bp.route("/api/emberstage-gate/slot/<slot_id>", methods=["DELETE"])
    def api_clear_slot(slot_id: str):
        try:
            return jsonify(sess.clear_slot(slot_id)), 200
        except ValueError as exc:
            return jsonify({"ok": False, "error": str(exc)}), 400

    @bp.route("/api/emberstage-gate/reset", methods=["POST"])
    def api_reset():
        return jsonify(sess.reset()), 200

    @bp.route("/api/emberstage-gate/export", methods=["POST"])
    def api_export():
        data = request.get_json(silent=True) or {}
        if not isinstance(data, dict):
            return jsonify({"ok": False, "error": "Expected JSON request body."}), 400
        try:
            res = sess.export_manifest(
                model_id=str(data.get("model_id") or ""),
                filename=str(data.get("filename") or ""),
            )
            return jsonify(res), 200
        except PermissionError as exc:
            return jsonify({"ok": False, "error": str(exc)}), 403
        except ValueError as exc:
            return jsonify({"ok": False, "error": str(exc)}), 400

    @bp.route("/api/emberstage-gate/thumb/<slot_id>", methods=["GET"])
    def api_thumb(slot_id: str):
        try:
            jpg = sess.render_slot_thumbnail_jpeg(slot_id)
            resp = Response(jpg, mimetype="image/jpeg")
            resp.headers["Cache-Control"] = "no-store"
            return resp
        except ValueError as exc:
            return jsonify({"ok": False, "error": str(exc)}), 400
        except FileNotFoundError as exc:
            return jsonify({"ok": False, "error": str(exc)}), 404

    return bp


def register_emberstage_gate(
    app,
    session: Optional[EmberStageGateSession] = None,
    *,
    export_dir: Optional[Path | str] = None,
    allowed_roots: Optional[Sequence[Path | str]] = None,
):
    """1-line registration helper for Flask Command Center (`app.register_blueprint`)."""
    bp = create_emberstage_gate_blueprint(
        session=session,
        export_dir=export_dir,
        allowed_roots=allowed_roots,
    )
    app.register_blueprint(bp)
    return bp


def create_flask_app(
    session: Optional[EmberStageGateSession] = None,
    *,
    export_dir: Optional[Path | str] = None,
    allowed_roots: Optional[Sequence[Path | str]] = None,
):
    """Create a standalone Flask app hosting the EmberStage 5-Angle Capture Gate."""
    from flask import Flask, Response

    app = Flask(__name__)
    register_emberstage_gate(app, session=session, export_dir=export_dir, allowed_roots=allowed_roots)

    @app.route("/", methods=["GET"])
    def _root():
        return Response(load_console_html(), mimetype="text/html")

    return app


# ---------------------------------------------------------------------------
# FastAPI Router Integration (EmberStage Pi 5 `studio_server/main.py` :8080)
# ---------------------------------------------------------------------------


def create_emberstage_gate_router(
    session: Optional[EmberStageGateSession] = None,
    *,
    export_dir: Optional[Path | str] = None,
    allowed_roots: Optional[Sequence[Path | str]] = None,
):
    """Create a drop-in FastAPI APIRouter for Pi 5 `studio_server/main.py`."""
    from fastapi import APIRouter, Body, HTTPException
    from fastapi.responses import HTMLResponse, JSONResponse, Response

    sess = session or EmberStageGateSession(export_dir=export_dir, allowed_roots=allowed_roots)
    router = APIRouter()

    @router.get("/emberstage-gate", response_class=HTMLResponse)
    def ui_page():
        return HTMLResponse(content=load_console_html())

    @router.get("/api/emberstage-gate/health")
    def api_health():
        return {
            "ok": True,
            "service": "emberstage_capture_gate",
            "backend": "fastapi",
            "schema_version": GATE_SCHEMA_VERSION,
            "slots_count": len(GUIDED_SLOTS),
        }

    @router.get("/api/emberstage-gate/slots")
    def api_slots():
        return {"ok": True, "slots": [dict(s) for s in GUIDED_SLOTS]}

    @router.get("/api/emberstage-gate/state")
    def api_state():
        return sess.get_state()

    @router.post("/api/emberstage-gate/evaluate")
    def api_evaluate(payload: Dict[str, Any] = Body(...)):
        try:
            return sess.evaluate_payload(payload)
        except PermissionError as exc:
            raise HTTPException(status_code=403, detail=str(exc))
        except FileNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc))
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc))

    @router.post("/api/emberstage-gate/slot/{slot_id}")
    def api_set_slot(slot_id: str, payload: Dict[str, Any] = Body(...)):
        if not isinstance(payload, dict) or (not payload.get("path") and not payload.get("image_base64")):
            raise HTTPException(status_code=400, detail="Expected JSON body with 'path' or 'image_base64'.")
        try:
            if payload.get("image_base64"):
                return sess.set_slot_base64(
                    slot_id,
                    str(payload["image_base64"]),
                    filename=str(payload.get("filename") or ""),
                    model_id=str(payload.get("model_id") or ""),
                )
            return sess.set_slot(slot_id, str(payload["path"]), model_id=str(payload.get("model_id") or ""))
        except PermissionError as exc:
            raise HTTPException(status_code=403, detail=str(exc))
        except FileNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc))
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc))

    @router.delete("/api/emberstage-gate/slot/{slot_id}")
    def api_clear_slot(slot_id: str):
        try:
            return sess.clear_slot(slot_id)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc))

    @router.post("/api/emberstage-gate/reset")
    def api_reset():
        return sess.reset()

    @router.post("/api/emberstage-gate/export")
    def api_export(payload: Optional[Dict[str, Any]] = Body(default=None)):
        data = payload if isinstance(payload, dict) else {}
        try:
            return sess.export_manifest(
                model_id=str(data.get("model_id") or ""),
                filename=str(data.get("filename") or ""),
            )
        except PermissionError as exc:
            raise HTTPException(status_code=403, detail=str(exc))
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc))

    @router.get("/api/emberstage-gate/thumb/{slot_id}")
    def api_thumb(slot_id: str):
        try:
            jpg = sess.render_slot_thumbnail_jpeg(slot_id)
            return Response(content=jpg, media_type="image/jpeg", headers={"Cache-Control": "no-store"})
        except ValueError as exc:
            return JSONResponse({"ok": False, "error": str(exc)}, status_code=400)
        except FileNotFoundError as exc:
            return JSONResponse({"ok": False, "error": str(exc)}, status_code=404)

    return router


def create_fastapi_app(
    session: Optional[EmberStageGateSession] = None,
    *,
    export_dir: Optional[Path | str] = None,
    allowed_roots: Optional[Sequence[Path | str]] = None,
):
    """Create a standalone FastAPI app hosting the EmberStage 5-Angle Capture Gate."""
    from fastapi import FastAPI
    from fastapi.responses import HTMLResponse

    app = FastAPI(title="EmberStage 5-Angle Capture Gate")
    router = create_emberstage_gate_router(
        session=session,
        export_dir=export_dir,
        allowed_roots=allowed_roots,
    )
    app.include_router(router)

    @app.get("/", response_class=HTMLResponse)
    def _root():
        return HTMLResponse(content=load_console_html())

    return app


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="EmberStage 5-Angle Capture Gate Preview Server")
    ap.add_argument("--backend", choices=["flask", "fastapi"], default="flask")
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=int(os.environ.get("EMBERSTAGE_GATE_PORT", "5059")))
    ap.add_argument("--export-dir", default="")
    args = ap.parse_args()

    exp = Path(args.export_dir) if args.export_dir else None
    if args.backend == "flask":
        app = create_flask_app(export_dir=exp)
        print(f"EmberStage 5-Angle Capture Gate (Flask) -> http://{args.host}:{args.port}/emberstage-gate")
        app.run(host=args.host, port=args.port, debug=False)
    else:
        import uvicorn

        app = create_fastapi_app(export_dir=exp)
        print(f"EmberStage 5-Angle Capture Gate (FastAPI) -> http://{args.host}:{args.port}/emberstage-gate")
        uvicorn.run(app, host=args.host, port=args.port)
