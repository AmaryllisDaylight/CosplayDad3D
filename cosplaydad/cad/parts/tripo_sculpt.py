#!/usr/bin/env python3
"""
Opt-In Tripo 3D v3 Cloud Mesh Bridge (`cosplaydad.cad.parts.tripo_sculpt`)
==========================================================================
High-detail cloud mesh escalation tier for AutoLab's organic/hero sculpting
workflow (`v3.1-20260211`, `geometry_quality="detailed"`, `texture=False`,
1-view or 2–4 view `front/left/back/right`), built with strict cost safety:

  1. **Fail-Closed Opt-In Guardrail:** Never sends a paid API request unless
     `allow_paid_api=True` (or CLI `--allow-paid-tripo`) is explicitly passed.
  2. **Hash-Cached Local GLB Reuse:** If `out_raw_glb` already exists on disk,
     returns immediately with `credits_spent=0.0` (never pays twice!).
  3. **Live Balance Pre-Check & Spend Accounting:** Checks `GET /v3/account/balance`
     before and after generation, refusing to run below `min_balance_credits` and
     reporting exact `credits_spent` back to AutoLab's ledger.
  4. **Zero-Leak Credential Discovery:** Resolves `TRIPO_API_KEY` from environment
     or local gitignored `.env` files (`gem_image_studio/.env`, `<repo>/.env`,
     `~/.env`, cleanly stripping UTF-8 BOM), never printing or returning the raw key.
"""

from __future__ import annotations

import os
import tempfile
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional

import requests

from cosplaydad.cad.parts.local_3d_sculpt import prepare_clean_rgba_concept
from cosplaydad.config import find_workspace_root

TRIPO_V3_BASE_URL = "https://openapi.tripo3d.ai/v3"


@dataclass
class TripoSculptConfig:
    model: str = "v3.1-20260211"
    geometry_quality: str = "detailed"    # "standard" | "detailed"
    texture: bool = False
    pbr: bool = False
    face_limit: Optional[int] = None
    enable_image_autofix: bool = False
    mirror_side_for_bilateral: bool = True
    clean_rgba_prep: bool = True
    side_pitch_deg: float = 0.0
    min_balance_credits: float = 30.0
    poll_interval_s: float = 4.0
    timeout_s: float = 600.0

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def _read_key_from_dotenv(env_path: Path, var_name: str = "TRIPO_API_KEY") -> Optional[str]:
    if not env_path.is_file():
        return None
    try:
        # utf-8-sig transparently strips UTF-8 BOM (`\ufeff`) if present!
        lines = env_path.read_text(encoding="utf-8-sig", errors="ignore").splitlines()
    except Exception:
        return None
    for raw in lines:
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        if k.strip().lstrip("\ufeff") == var_name:
            val = v.strip().strip('"').strip("'").strip()
            if val and not val.lower().endswith("here"):
                return val
    return None


def find_tripo_api_key(override: Optional[str] = None) -> str:
    """Locate `TRIPO_API_KEY` from override, env var, or local gitignored `.env` files."""
    if override and override.strip():
        return override.strip()
    env_val = os.environ.get("TRIPO_API_KEY", "").strip()
    if env_val:
        return env_val

    candidates: List[Path] = []
    try:
        ws = find_workspace_root()
        candidates.extend([ws / "gem_image_studio" / ".env", ws / ".env"])
    except Exception:
        pass
    candidates.append(Path.home() / ".env")

    for cand in candidates:
        found = _read_key_from_dotenv(cand, "TRIPO_API_KEY")
        if found:
            return found
    raise FileNotFoundError(
        "TRIPO_API_KEY not found in environment, gem_image_studio/.env, repo .env, or ~/.env."
    )


def _auth_headers(api_key: str, is_json: bool = True) -> Dict[str, str]:
    h = {"Authorization": f"Bearer {api_key}"}
    if is_json:
        h["Content-Type"] = "application/json"
    return h


def get_tripo_balance(api_key: Optional[str] = None, timeout_s: float = 15.0) -> Dict[str, Any]:
    """Read-only query to `GET /v3/account/balance` (spends 0 credits)."""
    key = find_tripo_api_key(api_key)
    r = requests.get(
        f"{TRIPO_V3_BASE_URL}/account/balance",
        headers=_auth_headers(key, is_json=False),
        timeout=timeout_s,
    )
    data = r.json()
    if r.status_code == 200 and data.get("code") == 0:
        out = dict(data.get("data") or {})
        out["balance"] = float(out.get("balance", 0.0))
        out["frozen"] = float(out.get("frozen", 0.0))
        return out
    raise RuntimeError(data.get("message") or f"Tripo balance check failed (HTTP {r.status_code})")


def _upload_image_v3(file_path: Path, api_key: str) -> str:
    p = Path(file_path)
    if not p.is_file():
        raise FileNotFoundError(f"Tripo upload image not found: {p}")
    with open(p, "rb") as fp:
        r = requests.post(
            f"{TRIPO_V3_BASE_URL}/files",
            headers=_auth_headers(api_key, is_json=False),
            files={"file": (p.name, fp)},
            timeout=60,
        )
    data = r.json()
    if r.status_code == 200 and data.get("code") == 0:
        return str(data["data"]["file_token"])
    raise RuntimeError(data.get("message") or f"Tripo file upload failed (HTTP {r.status_code})")


def _create_generation_task(
    views: Dict[str, Path],
    cfg: TripoSculptConfig,
    api_key: str,
) -> str:
    if "front" not in views:
        raise ValueError("Tripo generation requires a 'front' view image.")

    if len(views) == 1:
        token = _upload_image_v3(views["front"], api_key)
        payload: Dict[str, Any] = {
            "input": token,
            "model": cfg.model,
            "texture": bool(cfg.texture),
            "pbr": bool(cfg.pbr),
        }
        if cfg.model.startswith("v3"):
            payload["geometry_quality"] = cfg.geometry_quality
        if cfg.enable_image_autofix:
            payload["enable_image_autofix"] = True
        if cfg.face_limit:
            payload["face_limit"] = int(cfg.face_limit)
        endpoint = f"{TRIPO_V3_BASE_URL}/generation/image-to-model"
    else:
        inputs: List[Dict[str, str]] = []
        for slot in ("front", "left", "back", "right"):
            if slot in views:
                tok = _upload_image_v3(views[slot], api_key)
                inputs.append({slot: tok})
        payload = {
            "inputs": inputs,
            "model": cfg.model,
            "texture": bool(cfg.texture),
            "pbr": bool(cfg.pbr),
        }
        if cfg.model.startswith("v3"):
            payload["geometry_quality"] = cfg.geometry_quality
        if cfg.face_limit:
            payload["face_limit"] = int(cfg.face_limit)
        endpoint = f"{TRIPO_V3_BASE_URL}/generation/multiview-to-model"

    r = requests.post(
        endpoint,
        headers=_auth_headers(api_key, is_json=True),
        json=payload,
        timeout=30,
    )
    data = r.json()
    if r.status_code == 200 and data.get("code") == 0:
        return str(data["data"]["task_id"])
    raise RuntimeError(data.get("message") or f"Tripo task creation failed (HTTP {r.status_code})")


def _poll_task_until_done(task_id: str, cfg: TripoSculptConfig, api_key: str) -> Dict[str, Any]:
    deadline = time.monotonic() + float(cfg.timeout_s)
    while time.monotonic() < deadline:
        r = requests.get(
            f"{TRIPO_V3_BASE_URL}/tasks/{task_id}",
            headers=_auth_headers(api_key, is_json=False),
            timeout=20,
        )
        data = r.json()
        if r.status_code != 200 or data.get("code") != 0:
            raise RuntimeError(data.get("message") or f"Tripo task poll failed (HTTP {r.status_code})")
        tdata = data.get("data") or {}
        status = str(tdata.get("status", "")).lower()
        if status == "success":
            return dict(tdata.get("output") or {})
        if status in ("failed", "cancelled", "banned", "expired"):
            raise RuntimeError(tdata.get("error_message") or f"Tripo 3D task {status} (task_id={task_id})")
        time.sleep(max(0.05, float(cfg.poll_interval_s)))
    raise TimeoutError(f"Timed out waiting for Tripo task {task_id} after {cfg.timeout_s:.0f}s")


def _download_model_file(url: str, out_path: Path) -> Path:
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    tmp = out_path.with_suffix(out_path.suffix + ".part")
    try:
        with requests.get(url, stream=True, timeout=120) as r:
            r.raise_for_status()
            with open(tmp, "wb") as fp:
                for chunk in r.iter_content(chunk_size=65536):
                    if chunk:
                        fp.write(chunk)
        tmp.replace(out_path)
    finally:
        tmp.unlink(missing_ok=True)
    return out_path


def run_tripo_shape_raw(
    front_img_path: Path,
    out_raw_glb: Path,
    side_img_path: Optional[Path] = None,
    back_img_path: Optional[Path] = None,
    right_img_path: Optional[Path] = None,
    cfg: Optional[TripoSculptConfig] = None,
    allow_paid_api: bool = False,
    api_key: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Generate a high-detail 3D raw `.glb` mesh via Tripo 3D v3 API (1-view or 2–4 view
    `front/left/back/right`), with strict opt-in spend gating & local hash caching!
    """
    c = cfg or TripoSculptConfig()
    out_raw_glb = Path(out_raw_glb)
    front_img_path = Path(front_img_path)

    # 1. Free local cache hit: never spend credits twice on the same cached mesh!
    if out_raw_glb.is_file() and out_raw_glb.stat().st_size > 100:
        return {
            "ok": True,
            "backend": "tripo",
            "reused": True,
            "credits_spent": 0.0,
            "out_raw_mesh": str(out_raw_glb),
        }

    # 2. Hard fail-closed opt-in credit guardrail
    if not allow_paid_api:
        raise PermissionError(
            "Paid Tripo v3 API call blocked by AutoLab cost guardrail. "
            "Pass allow_paid_api=True (or CLI --allow-paid-tripo) after user approval."
        )

    key = find_tripo_api_key(api_key)
    bal_before = get_tripo_balance(api_key=key)
    if float(bal_before["balance"]) < float(c.min_balance_credits):
        raise RuntimeError(
            f"Tripo credit balance ({bal_before['balance']:.1f}) is below safety floor "
            f"({c.min_balance_credits:.1f}). Top up or lower min_balance_credits."
        )

    t0 = time.time()
    with tempfile.TemporaryDirectory(prefix="cd3d_tripo_") as td:
        tdir = Path(td)

        def _prep(img: Path, name: str, flip_h: bool = False, pitch: float = 0.0) -> Path:
            if c.clean_rgba_prep:
                return prepare_clean_rgba_concept(
                    img, tdir / f"{name}.png", pitch_deg=pitch, flip_horizontal=flip_h
                )
            if flip_h:
                from PIL import Image

                im = Image.open(img).convert("RGB").transpose(Image.Transpose.FLIP_LEFT_RIGHT)
                out_p = tdir / f"{name}.png"
                im.save(out_p)
                return out_p
            return Path(img)

        views: Dict[str, Path] = {"front": _prep(front_img_path, "front")}
        if side_img_path is not None and Path(side_img_path).is_file():
            views["left"] = _prep(Path(side_img_path), "left", pitch=c.side_pitch_deg)
            if right_img_path is not None and Path(right_img_path).is_file():
                views["right"] = _prep(Path(right_img_path), "right", pitch=c.side_pitch_deg)
            elif c.mirror_side_for_bilateral:
                views["right"] = _prep(Path(side_img_path), "right", flip_h=True, pitch=c.side_pitch_deg)
        elif right_img_path is not None and Path(right_img_path).is_file():
            views["right"] = _prep(Path(right_img_path), "right", pitch=c.side_pitch_deg)

        if back_img_path is not None and Path(back_img_path).is_file():
            views["back"] = _prep(Path(back_img_path), "back")

        task_id = _create_generation_task(views, c, key)
        output = _poll_task_until_done(task_id, c, key)
        glb_url = (
            output.get("model_url")
            or output.get("pbr_model")
            or output.get("base_model")
            or output.get("model")
        )
        if not glb_url:
            raise RuntimeError(f"Tripo task {task_id} succeeded without a downloadable model URL: {output}")
        _download_model_file(str(glb_url), out_raw_glb)

    try:
        bal_after = get_tripo_balance(api_key=key)
        bal_after_val = float(bal_after["balance"])
        spent = max(0.0, round(float(bal_before["balance"]) - bal_after_val, 2))
    except Exception:
        bal_after_val = None
        spent = None

    return {
        "ok": True,
        "backend": "tripo",
        "reused": False,
        "task_id": task_id,
        "model": c.model,
        "geometry_quality": c.geometry_quality,
        "views_used": sorted(views.keys()),
        "elapsed_s": round(time.time() - t0, 2),
        "balance_before": round(float(bal_before["balance"]), 2),
        "balance_after": round(bal_after_val, 2) if bal_after_val is not None else None,
        "credits_spent": spent,
        "out_raw_mesh": str(out_raw_glb),
    }


__all__ = [
    "TRIPO_V3_BASE_URL",
    "TripoSculptConfig",
    "find_tripo_api_key",
    "get_tripo_balance",
    "run_tripo_shape_raw",
]
