#!/usr/bin/env python3
"""
Reusable Local RTX 3090 Normal-Bridged 3D Sculptor (`hi3dgen_engine.py`)
========================================================================
Pillar B of the Zero-Tripo @CosplayDad3D 2D-to-3D Foundry Toolset.

Wraps MIT-licensed `Stable-X/Hi3DGen` (`trellis-normal-v0-1` + `yoso-normal-v1-8-1`
+ `BiRefNet`) inside `~/.cosplaydad3d/sculpt3d_venv` with sequential VRAM staging so
peak GPU memory stays <8.5 GB on an RTX 3090 even alongside desktop apps:

  Stage 1: BiRefNet alpha cutout & 1024px centering (optional if RGBA already provided)
  Stage 2: `Stable-X/yoso-normal-v1-8-1` high-detail surface-normal bridge
  Stage 3: `Stable-X/trellis-normal-v0-1` sparse-structure + SLAT flow-matching mesh

Supports both single-image calls and multi-image batch mode (loads each model only
once across an entire batch of modular hero sculpts!).
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional

from PIL import Image


DEFAULT_SCULPT3D_VENV = Path.home() / ".cosplaydad3d" / "sculpt3d_venv"
DEFAULT_STABLE3DGEN_REPO = Path.home() / ".cosplaydad3d" / "tools" / "Stable3DGen"


def find_sculpt3d_python(override: Optional[Path] = None) -> Path:
    candidates = [
        override,
        Path(os.environ["CD3D_SCULPT3D_PYTHON"]) if os.environ.get("CD3D_SCULPT3D_PYTHON") else None,
        DEFAULT_SCULPT3D_VENV / "Scripts" / "python.exe",
        DEFAULT_SCULPT3D_VENV / "bin" / "python",
    ]
    for cand in candidates:
        if cand is not None and Path(cand).is_file():
            return Path(cand)
    raise FileNotFoundError(f"sculpt3d_venv Python not found at {DEFAULT_SCULPT3D_VENV}")


@dataclass
class Hi3DGenConfig:
    seed: int = 42
    ss_steps: int = 50
    ss_cfg: float = 3.0
    slat_steps: int = 12       # 6 default, 12 slightly crisper surface normals
    slat_cfg: float = 3.0
    normal_res: int = 768
    preprocess_res: int = 1024


def _ensure_weights(weights_dir: Path) -> Dict[str, Path]:
    from huggingface_hub import snapshot_download

    weights_dir.mkdir(parents=True, exist_ok=True)
    model_ids = [
        "Stable-X/trellis-normal-v0-1",
        "Stable-X/yoso-normal-v1-8-1",
        "ZhengPeng7/BiRefNet",
    ]
    paths: Dict[str, Path] = {}
    for mid in model_ids:
        short = mid.split("/")[-1]
        local_dir = weights_dir / short
        if local_dir.is_dir() and any(local_dir.iterdir()):
            paths[mid] = local_dir
            continue
        print(f"[hi3dgen] Downloading {mid} -> {local_dir} ...")
        snapshot_download(repo_id=mid, local_dir=str(local_dir), force_download=False)
        paths[mid] = local_dir
    return paths


def _worker_main(args: argparse.Namespace) -> None:
    os.environ["SPCONV_ALGO"] = "native"
    repo_dir = Path(args.stable3dgen_repo).resolve()
    os.chdir(repo_dir)
    if str(repo_dir) not in sys.path:
        sys.path.insert(0, str(repo_dir))

    import gc
    import torch
    from hi3dgen.pipelines import Hi3DGenPipeline

    t0 = time.time()
    weights_dir = repo_dir / "weights"
    _ensure_weights(weights_dir)

    jobs = json.loads(Path(args.batch_json).read_text(encoding="utf-8"))
    print(f"[hi3dgen] Running batch of {len(jobs)} job(s) with sequential VRAM staging...")

    # Stage 1: Preprocess all images (only loads BiRefNet if an input lacks alpha!)
    prepped_imgs: List[Image.Image] = []
    need_birefnet = False
    for job in jobs:
        im = Image.open(job["input_image"])
        if im.mode != "RGBA":
            need_birefnet = True
            break

    if need_birefnet:
        # Lightweight helper instance just for preprocess_image with BiRefNet
        from transformers import AutoModelForImageSegmentation
        from torchvision import transforms
        import numpy as np

        print("[hi3dgen] Stage 1: Loading BiRefNet for clean foreground masking...")
        birefnet = AutoModelForImageSegmentation.from_pretrained(
            str(weights_dir / "BiRefNet"), trust_remote_code=True
        ).cuda().eval()
        tf = transforms.Compose([
            transforms.Resize((1024, 1024)),
            transforms.ToTensor(),
            transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]),
        ])
    else:
        birefnet = None
        tf = None

    def _center_pad_rgba(rgba_im: Image.Image, resolution: int) -> Image.Image:
        import numpy as np

        arr = np.array(rgba_im)
        alpha = arr[:, :, 3]
        bbox = np.argwhere(alpha > 0.8 * 255)
        if len(bbox) == 0:
            return rgba_im.convert("RGB").resize((resolution, resolution), Image.Resampling.LANCZOS)
        x0, y0, x1, y1 = int(bbox[:, 1].min()), int(bbox[:, 0].min()), int(bbox[:, 1].max()), int(bbox[:, 0].max())
        cx, cy = (x0 + x1) / 2.0, (y0 + y1) / 2.0
        sz = int(max(x1 - x0, y1 - y0) * 1.18)
        bx0 = max(0, int(cx - sz // 2))
        by0 = max(0, int(cy - sz // 2))
        bx1 = min(rgba_im.width, int(cx + sz // 2))
        by1 = min(rgba_im.height, int(cy + sz // 2))
        crop = rgba_im.crop((bx0, by0, bx1, by1))
        w, h = crop.size
        side = max(w, h)
        canvas = Image.new("RGBA", (side, side), (0, 0, 0, 0))
        canvas.paste(crop, ((side - w) // 2, (side - h) // 2))
        canvas = canvas.resize((resolution, resolution), Image.Resampling.LANCZOS)
        out = np.array(canvas).astype(np.float32) / 255.0
        out = np.dstack((out[:, :, :3] * out[:, :, 3:4], out[:, :, 3]))
        return Image.fromarray((out * 255).astype(np.uint8), mode="RGBA")

    for job in jobs:
        im = Image.open(job["input_image"])
        res_p = int(job.get("preprocess_res", 1024))
        has_alpha = im.mode == "RGBA" and (im.getextrema()[3][0] < 250)
        if has_alpha:
            rgba = im
        else:
            import numpy as np
            rgb = im.convert("RGB")
            if max(rgb.size) > 1024:
                sc = 1024.0 / max(rgb.size)
                rgb = rgb.resize((int(rgb.width * sc), int(rgb.height * sc)), Image.Resampling.LANCZOS)
            inp = tf(rgb).unsqueeze(0).cuda()
            with torch.no_grad():
                pred = birefnet(inp)[-1].sigmoid().cpu()[0].squeeze()
            mask = (np.array(transforms.ToPILImage()(pred).resize(rgb.size)) > 128).astype(np.uint8)
            rgba_arr = np.array(rgb.convert("RGBA"))
            rgba_arr[:, :, 3] = mask * 255
            rgba = Image.fromarray(rgba_arr, mode="RGBA")
        prepped = _center_pad_rgba(rgba, res_p)
        prepped_imgs.append(prepped)

    if birefnet is not None:
        del birefnet
        gc.collect()
        torch.cuda.empty_cache()

    # Stage 2: StableNormal yoso-normal-v1-8-1 normal bridge for all jobs
    print("[hi3dgen] Stage 2: Running Stable-X/yoso-normal-v1-8-1 normal bridge...")
    hub_local = Path(torch.hub.get_dir()) / "hugoycj_StableNormal_main"
    if hub_local.is_dir():
        normal_predictor = torch.hub.load(
            str(hub_local),
            "StableNormal_turbo",
            yoso_version="yoso-normal-v1-8-1",
            source="local",
            local_cache_dir=str(weights_dir),
        )
    else:
        normal_predictor = torch.hub.load(
            "hugoycj/StableNormal",
            "StableNormal_turbo",
            trust_repo=True,
            yoso_version="yoso-normal-v1-8-1",
            local_cache_dir=str(weights_dir),
        )

    normal_imgs: List[Image.Image] = []
    for job, prep in zip(jobs, prepped_imgs):
        n_res = int(job.get("normal_res", 768))
        n_im = normal_predictor(prep, resolution=n_res, match_input_resolution=True, data_type="object")
        normal_imgs.append(n_im)
        n_out = job.get("out_normal_png")
        if n_out:
            Path(n_out).parent.mkdir(parents=True, exist_ok=True)
            n_im.save(n_out)

    del normal_predictor
    gc.collect()
    torch.cuda.empty_cache()

    # Stage 3: Hi3DGenPipeline (`Stable-X/trellis-normal-v0-1`) -> 3D Mesh
    print("[hi3dgen] Stage 3: Loading Hi3DGenPipeline (trellis-normal-v0-1) on CUDA...")
    pipe = Hi3DGenPipeline.from_pretrained(str(weights_dir / "trellis-normal-v0-1"))
    pipe.cuda()

    for idx, (job, n_im) in enumerate(zip(jobs, normal_imgs)):
        tj = time.time()
        out_glb = Path(job["out_glb"])
        out_glb.parent.mkdir(parents=True, exist_ok=True)
        outputs = pipe.run(
            n_im,
            seed=int(job.get("seed", 42)),
            formats=["mesh"],
            preprocess_image=False,
            sparse_structure_sampler_params={
                "steps": int(job.get("ss_steps", 50)),
                "cfg_strength": float(job.get("ss_cfg", 3.0)),
            },
            slat_sampler_params={
                "steps": int(job.get("slat_steps", 12)),
                "cfg_strength": float(job.get("slat_cfg", 3.0)),
            },
        )
        mesh = outputs["mesh"][0].to_trimesh(transform_pose=True)
        mesh.export(str(out_glb))
        print(
            f"[hi3dgen] [{idx+1}/{len(jobs)}] Saved {out_glb.name} "
            f"({len(mesh.faces):,} tris, {time.time() - tj:.1f}s)"
        )
        torch.cuda.empty_cache()

    del pipe
    gc.collect()
    torch.cuda.empty_cache()
    print(f"[hi3dgen] Batch DONE in {time.time() - t0:.1f}s")


def run_hi3dgen_batch(
    jobs: List[Dict[str, Any]],
    cfg: Optional[Hi3DGenConfig] = None,
    force: bool = False,
) -> List[Path]:
    """
    Run Hi3DGen on 1 or more images. Each job dict needs:
      - `input_image`: str | Path
      - `out_glb`: str | Path
      - optional `out_normal_png`: str | Path
    """
    cfg = cfg or Hi3DGenConfig()
    todo = []
    all_out: List[Path] = []
    for j in jobs:
        out_glb = Path(j["out_glb"])
        all_out.append(out_glb)
        if not force and out_glb.is_file() and out_glb.stat().st_size > 10_000:
            continue
        item = asdict(cfg)
        item.update({k: str(v) if isinstance(v, Path) else v for k, v in j.items()})
        todo.append(item)

    if not todo:
        return all_out

    import tempfile
    py = find_sculpt3d_python()
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as tf:
        json.dump(todo, tf, indent=2)
        batch_json = Path(tf.name)
    try:
        cmd = [
            str(py),
            str(Path(__file__).resolve()),
            "--worker",
            "--batch-json", str(batch_json),
            "--stable3dgen-repo", str(DEFAULT_STABLE3DGEN_REPO),
        ]
        env = os.environ.copy()
        env["PYTHONUTF8"] = "1"
        res = subprocess.run(cmd, env=env, text=True)
        if res.returncode != 0:
            raise RuntimeError(f"Hi3DGen worker failed with exit code {res.returncode}")
    finally:
        batch_json.unlink(missing_ok=True)
    return all_out


def run_hi3dgen_single(
    input_image: Path,
    out_glb: Path,
    out_normal_png: Optional[Path] = None,
    cfg: Optional[Hi3DGenConfig] = None,
    force: bool = False,
) -> Path:
    job = {"input_image": str(input_image), "out_glb": str(out_glb)}
    if out_normal_png is not None:
        job["out_normal_png"] = str(out_normal_png)
    return run_hi3dgen_batch([job], cfg=cfg, force=force)[0]


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Local RTX 3090 Hi3DGen Normal-Bridged 3D Sculptor")
    p.add_argument("--worker", action="store_true")
    p.add_argument("--batch-json", type=str)
    p.add_argument("--stable3dgen-repo", type=str, default=str(DEFAULT_STABLE3DGEN_REPO))
    p.add_argument("--input-image", type=str)
    p.add_argument("--out-glb", type=str)
    p.add_argument("--out-normal-png", type=str)
    a = p.parse_args()
    if a.worker:
        _worker_main(a)
    elif a.input_image and a.out_glb:
        run_hi3dgen_single(
            Path(a.input_image),
            Path(a.out_glb),
            Path(a.out_normal_png) if a.out_normal_png else None,
        )
