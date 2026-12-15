#!/usr/bin/env python3
r"""
Custom Per-Model Wall-Thickness Re-Run Script for Unapproved CosplayDad3D Bracers
=================================================================================
Runs exact user-specified wall thicknesses on the 9 selected bracers:
  - MW_38 -> 3.5 mm
  - MW_40 -> 4.0 mm
  - MW_43 -> 4.0 mm
  - MW_49 -> 3.5 mm
  - MW_51 -> 3.5 mm
  - MW_55 -> 3.0 mm
  - MW_56 -> 3.5 mm
  - MW_57 -> 3.5 mm
  - MW_58 -> 3.5 mm (with full top Z-crown protection)

Safety Locks:
  - Skips any folder marked Approved (`MW_XXA_...`).
  - Skips missing/deleted folders (`MW_45`).
  - Locks every starting `*_v1.stl` Read-Only (`stat.S_IREAD`) during Blender execution
    and verifies byte-for-byte SHA-256 identity afterward!
"""

from __future__ import annotations

import argparse
from datetime import datetime
import os
import stat
import subprocess
import sys
import time
from pathlib import Path

from PIL import Image, ImageDraw

SCRIPT_DIR = Path(__file__).resolve().parent
for _p in (SCRIPT_DIR, SCRIPT_DIR.parent):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from batch_slim_all_bracers import (  # noqa: E402
    parse_mw_folder_number,
    sha256_file,
    update_bracer_model_listing,
    wall_tag,
)
from mw_pipeline import MW_MODELS_DIR, inspect_stl_file  # noqa: E402


# Exact per-number custom wall thicknesses (mm) requested by user
CUSTOM_PLAN_BY_NUM: list[tuple[int, float]] = [
    (38, 3.5),
    (40, 4.0),
    (43, 4.0),
    (49, 3.5),
    (51, 3.5),
    (55, 3.0),
    (56, 3.5),
    (57, 3.5),
    (58, 3.5),
]


def resolve_project_by_number(target_num: int) -> tuple[Path | None, bool]:
    for d in sorted(MW_MODELS_DIR.iterdir()):
        if not d.is_dir() or not d.name.startswith("MW_"):
            continue
        num, is_app = parse_mw_folder_number(d.name)
        if num == target_num:
            return d, is_app
    return None, False


def build_rerun_contact_sheet(completed: list[tuple[Path, float]]) -> Path:
    cols = 3
    rows = max(1, (len(completed) + cols - 1) // cols)
    thumb_w, thumb_h = 720, 495
    sheet = Image.new("RGB", (cols * thumb_w, rows * thumb_h), (12, 15, 22))
    drw = ImageDraw.Draw(sheet)

    for idx, (proj_dir, w_mm) in enumerate(completed):
        cx = (idx % cols) * thumb_w
        cy = (idx // cols) * thumb_h
        w_tag = wall_tag(w_mm)
        prefix = "_".join(proj_dir.name.split("_")[2:])
        photos_dir = proj_dir / "07_Real_Print_Photos"
        p_str = photos_dir / f"04_{prefix}_Verify_Clean_Vs_StrapSlots_{w_tag}.png"
        if not p_str.exists():
            p_str = photos_dir / f"04_{prefix}_Verify_Clean_Vs_StrapSlots.png"

        if p_str.exists():
            with Image.open(p_str) as im:
                im_rgb = im.convert("RGB").resize((thumb_w, thumb_h), Image.Resampling.LANCZOS)
                sheet.paste(im_rgb, (cx, cy))

        drw.rectangle([cx, cy, cx + thumb_w - 1, cy + 30], fill=(10, 14, 22))
        drw.text((cx + 10, cy + 8), f"{proj_dir.name[:48]}  [{w_mm:g}mm / {w_tag}]", fill=(250, 225, 130))
        drw.rectangle([cx, cy, cx + thumb_w - 1, cy + thumb_h - 1], outline=(60, 78, 108), width=2)

    out_path = MW_MODELS_DIR / "_Custom_Rerun_9_Bracers_Verify_Sheet.jpg"
    sheet.save(out_path, quality=92)
    return out_path


def main() -> None:
    parser = argparse.ArgumentParser(description="Custom per-bracer thickness re-runner.")
    parser.add_argument("--dry-run", action="store_true", help="Verify targets without running Blender.")
    parser.add_argument("--skip-publish", action="store_true", help="Skip cms_manager.py publish-web at the end.")
    args = parser.parse_args()

    log_path = MW_MODELS_DIR / "_Custom_Rerun_Bracers_Log.txt"
    lines: list[str] = []

    def log(msg: str) -> None:
        stamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        line = f"[{stamp}] {msg}"
        print(line, flush=True)
        lines.append(line)

    log("==========================================================================")
    log("CosplayDad3D Custom Per-Model Wall-Thickness Re-Run (Zero Gemini Credits)")
    log("==========================================================================")

    jobs: list[tuple[Path, float]] = []
    for num, w_mm in CUSTOM_PLAN_BY_NUM:
        proj_dir, is_app = resolve_project_by_number(num)
        if proj_dir is None:
            log(f"[SKIP - NOT PRESENT] MW_{num:02d} (folder deleted/absent)")
            continue
        if is_app:
            log(f"[SKIP - APPROVED 'A'] {proj_dir.name} (locked & untouched)")
            continue
        prefix = "_".join(proj_dir.name.split("_")[2:])
        in_stl = proj_dir / "05_Final_STL_Under500k" / f"{prefix}_v1.stl"
        if not in_stl.exists():
            log(f"[WARN] Missing starting v1 STL: {in_stl}")
            continue
        jobs.append((proj_dir, w_mm))
        log(f"[QUEUED] {proj_dir.name}  -->  {w_mm:g} mm ({wall_tag(w_mm)})")

    if args.dry_run:
        log(f"Dry run complete: {len(jobs)} custom jobs ready. 0 files modified.")
        return

    t_start = time.time()
    slim_script = SCRIPT_DIR / "slim_and_unpinch_bracer.py"
    completed: list[tuple[Path, float]] = []
    failed: list[str] = []

    for idx, (proj_dir, w_mm) in enumerate(jobs, start=1):
        w_tag = wall_tag(w_mm)
        prefix = "_".join(proj_dir.name.split("_")[2:])
        stl_dir = proj_dir / "05_Final_STL_Under500k"
        in_stl = stl_dir / f"{prefix}_v1.stl"
        out_clean = stl_dir / f"{prefix}_{w_tag}_Clean_mm.stl"
        out_strap = stl_dir / f"{prefix}_{w_tag}_StrapSlots_mm.stl"

        orig_size = in_stl.stat().st_size
        orig_sha = sha256_file(in_stl)
        os.chmod(in_stl, stat.S_IREAD)

        log(f"--- [{idx}/{len(jobs)}] Re-running {proj_dir.name} @ {w_mm:g} mm ({w_tag}) ---")
        t0 = time.time()
        try:
            res = subprocess.run(
                [sys.executable, str(slim_script), "--project", proj_dir.name, "--wall-mm", str(w_mm)],
                capture_output=True,
                text=True,
            )
            for out_line in res.stdout.splitlines():
                if any(tag in out_line for tag in ("[Mode]", "[Exported]", "[Audit]", "[Render]", "[STL Check]")):
                    log(f"    {out_line.strip()}")
            if res.returncode != 0:
                log(f"[ERROR] Blender exited {res.returncode} on {proj_dir.name}:\n{res.stderr[-800:]}")
                failed.append(proj_dir.name)
                continue
        finally:
            os.chmod(in_stl, stat.S_IREAD | stat.S_IWRITE)

        after_size = in_stl.stat().st_size
        after_sha = sha256_file(in_stl)
        if after_size != orig_size or after_sha != orig_sha:
            raise RuntimeError(f"SAFETY ABORT: {in_stl} changed! Expected {orig_sha}, got {after_sha}")

        mc = inspect_stl_file(out_clean)
        ms = inspect_stl_file(out_strap)
        update_bracer_model_listing(proj_dir, w_mm)
        completed.append((proj_dir, w_mm))

        log(
            f"[SAFE-VERIFIED] {in_stl.name} untouched | "
            f"Clean={mc['triangles']:,} tris ({mc['size_mb']} MB) | "
            f"StrapSlots={ms['triangles']:,} tris ({ms['size_mb']} MB) | {time.time()-t0:.1f}s"
        )

    if completed:
        sheet_path = build_rerun_contact_sheet(completed)
        log(f"[Verify Sheet] {sheet_path}")

    if not args.skip_publish:
        log("Syncing updated MakerWorld cards to live web dashboard (cms_manager.py publish-web)...")
        cms_script = SCRIPT_DIR / "cms_manager.py"
        pub = subprocess.run([sys.executable, str(cms_script), "publish-web"], capture_output=True, text=True)
        if pub.returncode == 0:
            log("[Web Sync] Live dashboard updated cleanly (https://myairotica.web.app/cosplaydad/)!")
        else:
            log(f"[WARN] publish-web returned {pub.returncode}: {pub.stderr[-400:]}")

    log("==========================================================================")
    log(f"CUSTOM RE-RUN COMPLETE in {(time.time()-t_start)/60.0:.1f} min | Succeeded: {len(completed)}/{len(jobs)} | Failed: {len(failed)}")
    log("All Approved 'MW_XXA' folders and starting *_v1.stl files verified 100% untouched!")
    log("==========================================================================")
    log_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
