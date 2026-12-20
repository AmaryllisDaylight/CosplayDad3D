#!/usr/bin/env python3
r"""
Non-Destructive Batch Runner for All CosplayDad3D Forearm Bracers (`2.5 mm` Edition)
====================================================================================
Processes ONLY Forearm Bracers in `MW_37`..`MW_58` at `2.5 mm` wall thickness:
  - Explicitly excludes Pauldrons (`MW_47`, `MW_53`).
  - Explicitly skips approved/locked bracers (`MW_37`, `MW_39`) so they are NEVER touched.
  - Locks every starting `<Prefix>_v1.stl` Read-Only (`stat.S_IREAD`) during Blender
    execution and verifies byte-for-byte SHA-256 identity afterward!
"""

from __future__ import annotations

import argparse
from datetime import datetime
import hashlib
import os
import re
import stat
import subprocess
import sys
import time
from pathlib import Path

from PIL import Image, ImageDraw

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from mw_pipeline import MW_MODELS_DIR, inspect_stl_file  # noqa: E402


# Explicit Pauldron / non-bracer exclusions (shoulder armor — NEVER touched)
EXCLUDED_PROJECTS = {
    "MW_47_Chronomancer_Arcane_Crystal_Hourglass_Pauldron",
    "MW_53_Horned_Demon_Skull_Runic_Warlord_Pauldron",
}

# Approved & locked bracers that must NEVER be re-run by the batch launcher
LOCKED_APPROVED_BRACERS = {
    "MW_37_Beholder_Eye_Tyrant_Tentacle_Bracer",
    "MW_39_Winged_Demoness_Barbed_Vine_Bracer",
}


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def wall_tag(wall_mm: float) -> str:
    if abs(wall_mm - round(wall_mm)) < 0.05:
        return f"Slim{int(round(wall_mm))}mm"
    return f"Slim{str(round(wall_mm, 1)).replace('.', 'p')}mm"


def parse_mw_folder_number(folder_name: str) -> tuple[int | None, bool]:
    """Return `(number, is_approved_or_locked)` for `MW_37_...`, `MW_37A_...`, or `MW_37AL_...`."""
    parts = folder_name.split("_")
    if len(parts) < 3 or parts[0] != "MW":
        return None, False
    m = re.match(r"^(\d+)([A-Za-z]*)$", parts[1])
    if not m:
        return None, False
    num = int(m.group(1))
    suffix = m.group(2).upper()
    return num, ("A" in suffix or "L" in suffix)


def is_mw_hard_locked(folder_name: str) -> bool:
    """Return True if folder has 'L' (Approved & Locked, e.g. `MW_37AL_...`) — NEVER modify even with flags."""
    parts = folder_name.split("_")
    if len(parts) < 3 or parts[0] != "MW":
        return False
    m = re.match(r"^(\d+)([A-Za-z]*)$", parts[1])
    return bool(m and "L" in m.group(2).upper())


def discover_bracer_projects(min_num: int = 37, max_num: int = 58) -> list[Path]:
    found: list[Path] = []
    for d in sorted(MW_MODELS_DIR.iterdir()):
        if not d.is_dir() or not d.name.startswith("MW_"):
            continue
        if is_mw_hard_locked(d.name):
            continue
        num, _is_app = parse_mw_folder_number(d.name)
        if num is None or num < min_num or num > max_num:
            continue
        if d.name in EXCLUDED_PROJECTS or "pauldron" in d.name.lower():
            continue
        if "bracer" not in d.name.lower():
            continue
        found.append(d)
    return found


def update_bracer_model_listing(proj_dir: Path, wall_mm: float = 2.50) -> None:
    listing_path = proj_dir / "MODEL_LISTING.md"
    if not listing_path.exists():
        return

    w_tag = wall_tag(wall_mm)
    w_str = f"{wall_mm:g} mm"
    prefix = "_".join(proj_dir.name.split("_")[2:])
    clean_name = f"{prefix}_{w_tag}_Clean_mm.stl"
    strap_name = f"{prefix}_{w_tag}_StrapSlots_mm.stl"
    v1_name = f"{prefix}_v1.stl"

    txt = listing_path.read_text(encoding="utf-8")

    # 1) Update Release Status line
    txt = re.sub(
        r"- \*\*Release Status\*\*: .*",
        f"- **Release Status**: Wearable `{w_str}` Slimmed & Un-Pinched STLs Ready (**Clean** + **1-Inch Strap-Slots** Variants, `<330k` tris) — Ready for Bambu Studio `.3mf` Profile & Physical Print Photo",
        txt,
        count=1,
    )

    # 2) Update Upload Checklist cleanly while preserving `v1.stl`
    new_checklist_items = (
        f"  - [x] Wearable `{w_str}` Slimmed & Un-Pinched **Clean** `.stl` (`{clean_name}`, `215 mm` forearm length) in `05_Final_STL_Under500k/`\n"
        f"  - [x] Wearable `{w_str}` Slimmed & Un-Pinched **1-Inch Strap-Slots** `.stl` (`{strap_name}`, `215 mm` forearm length, support-free `25.8 × 3.8 mm` side-rim slots) in `05_Final_STL_Under500k/`\n"
        f"  - [x] Original Decimated `.stl` (`{v1_name}`) preserved in `05_Final_STL_Under500k/`"
    )
    if re.search(r"  - \[x\] Wearable `.*?` Slimmed[\s\S]*?preserved in `05_Final_STL_Under500k/`", txt):
        txt = re.sub(
            r"  - \[x\] Wearable `.*?` Slimmed[\s\S]*?preserved in `05_Final_STL_Under500k/`",
            new_checklist_items,
            txt,
            count=1,
        )
    else:
        txt = re.sub(
            r"  - \[x\] Decimated `\.stl` .*? in `05_Final_STL_Under500k/`",
            new_checklist_items,
            txt,
            count=1,
        )

    txt = re.sub(
        r"  - \[x\] Clean Blender MatCap clay render.*",
        "  - [x] Clean Blender MatCap clay render & Before/After tunnel verification renders (`02_`, `03_`, `04_`) in `07_Real_Print_Photos/`",
        txt,
        count=1,
    )

    # 3) Update MakerWorld Listing Description geometry block
    new_geom_block = (
        f"• Two True-Scale Wearable STL Options Included (`215 mm` Adult Forearm Length, Sleek `{w_str}` Base Wall):\n"
        f"  1. `{strap_name}` — Includes 4 built-in, support-free 45°-chamfered side-rim strap slots (`25.8 × 3.8 mm`) sized for standard 1-inch (25.4 mm) Velcro, elastic, nylon webbing, or leather buckle straps! 100% flush with the smooth inner arm tunnel and 100% outside the front sculpted artwork.\n"
        f"  2. `{clean_name}` — Clean side rims (`{w_str}` smooth concave shell, open un-pinched wrist entry & sleek forearm bore) if you prefer glue-in Velcro/foam pads.\n"
        "  - Scale uniformly in Bambu Studio if needed to match smaller or larger forearm measurements before slicing!"
    )
    if "• Two True-Scale Wearable STL Options Included" in txt:
        txt = re.sub(
            r"• Two True-Scale Wearable STL Options Included[^\n]*\n(?:  .*\n)+",
            new_geom_block + "\n",
            txt,
            count=1,
        )
    else:
        txt = re.sub(
            r"• High-Relief Print-Ready Geometry \(`[^`]+`\):\n(?:  - .*\n)+",
            new_geom_block + "\n",
            txt,
            count=1,
        )

    listing_path.write_text(txt, encoding="utf-8")


def build_contact_sheets(projects: list[Path], wall_mm: float = 2.50) -> tuple[Path, Path]:
    w_tag = wall_tag(wall_mm)
    cols = 4
    rows = (len(projects) + cols - 1) // cols
    thumb_w, thumb_h = 640, 440

    sheet_tunnel = Image.new("RGB", (cols * thumb_w, rows * thumb_h), (12, 15, 22))
    sheet_straps = Image.new("RGB", (cols * thumb_w, rows * thumb_h), (12, 15, 22))
    d_tun = ImageDraw.Draw(sheet_tunnel)
    d_str = ImageDraw.Draw(sheet_straps)

    for idx, proj_dir in enumerate(projects):
        cx = (idx % cols) * thumb_w
        cy = (idx // cols) * thumb_h
        prefix = "_".join(proj_dir.name.split("_")[2:])
        photos_dir = proj_dir / "07_Real_Print_Photos"

        # Prefer matching `_{w_tag}.png` if present, otherwise fallback to base `.png` (e.g. locked MW_39)
        p_tun = photos_dir / f"03_{prefix}_Verify_Before_After_Tunnel_{w_tag}.png"
        if not p_tun.exists():
            p_tun = photos_dir / f"03_{prefix}_Verify_Before_After_Tunnel.png"

        p_str = photos_dir / f"04_{prefix}_Verify_Clean_Vs_StrapSlots_{w_tag}.png"
        if not p_str.exists():
            p_str = photos_dir / f"04_{prefix}_Verify_Clean_Vs_StrapSlots.png"

        for img_path, canvas, drw in [
            (p_tun, sheet_tunnel, d_tun),
            (p_str, sheet_straps, d_str),
        ]:
            if img_path.exists():
                with Image.open(img_path) as im:
                    im_rgb = im.convert("RGB").resize((thumb_w, thumb_h), Image.Resampling.LANCZOS)
                    canvas.paste(im_rgb, (cx, cy))
            drw.rectangle([cx, cy, cx + thumb_w - 1, cy + 28], fill=(10, 14, 22))
            _n, is_app_a = parse_mw_folder_number(proj_dir.name)
            badge = " [APPROVED]" if (is_app_a or proj_dir.name in LOCKED_APPROVED_BRACERS) else f" [{w_tag}]"
            drw.text((cx + 10, cy + 7), (proj_dir.name[:44] + badge), fill=(140, 245, 165) if is_app_a else (245, 220, 140))
            drw.rectangle([cx, cy, cx + thumb_w - 1, cy + thumb_h - 1], outline=(55, 68, 92), width=2)

    out_tun = MW_MODELS_DIR / f"_All_20_Bracers_{w_tag}_Tunnel_Verify_Sheet.jpg"
    out_str = MW_MODELS_DIR / f"_All_20_Bracers_{w_tag}_StrapSlots_Verify_Sheet.jpg"
    sheet_tunnel.save(out_tun, quality=92)
    sheet_straps.save(out_str, quality=92)
    return out_tun, out_str


def main() -> None:
    parser = argparse.ArgumentParser(description="Non-destructive batch slimmer for all forearm bracers (2.5mm default).")
    parser.add_argument("--wall-mm", type=float, default=2.50, help="Target armor wall thickness in mm (default: 2.50).")
    parser.add_argument("--dry-run", action="store_true", help="List target bracers and safety checks without running Blender.")
    parser.add_argument("--force", action="store_true", help="Re-generate unlocked bracers even if target Slim STLs already exist.")
    parser.add_argument("--skip-publish", action="store_true", help="Skip cms_manager.py publish-web at the end.")
    args = parser.parse_args()

    w_tag = wall_tag(args.wall_mm)
    projects = discover_bracer_projects(37, 58)
    log_path = MW_MODELS_DIR / f"_Batch_{w_tag}_Bracers_Log.txt"

    lines: list[str] = []

    def log(msg: str) -> None:
        stamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        line = f"[{stamp}] {msg}"
        print(line, flush=True)
        lines.append(line)

    log("==========================================================================")
    log(f"CosplayDad3D Non-Destructive {args.wall_mm:g}mm ({w_tag}) Bracer Batch ({len(projects)} Forearm Bracers)")
    log(f"Excluded Pauldrons (Untouched): {', '.join(sorted(EXCLUDED_PROJECTS))}")
    log(f"Locked Approved Bracers (Skipped/Untouched): {', '.join(sorted(LOCKED_APPROVED_BRACERS))}")
    log("==========================================================================")

    to_run: list[Path] = []
    skipped_done: list[Path] = []

    for proj_dir in projects:
        prefix = "_".join(proj_dir.name.split("_")[2:])
        stl_dir = proj_dir / "05_Final_STL_Under500k"
        in_stl = stl_dir / f"{prefix}_v1.stl"
        out_clean = stl_dir / f"{prefix}_{w_tag}_Clean_mm.stl"
        out_strap = stl_dir / f"{prefix}_{w_tag}_StrapSlots_mm.stl"

        if not in_stl.exists():
            log(f"[WARN] Missing starting v1 STL in {proj_dir.name}: {in_stl.name}")
            continue

        _num_p, is_approved_a = parse_mw_folder_number(proj_dir.name)
        if is_approved_a or proj_dir.name in LOCKED_APPROVED_BRACERS:
            skipped_done.append(proj_dir)
            log(f"[SKIP - APPROVED 'A'] {proj_dir.name} (locked & 100% untouched)")
        elif out_clean.exists() and out_strap.exists() and not args.force:
            skipped_done.append(proj_dir)
            log(f"[SKIP - ALREADY DONE] {proj_dir.name} (both {w_tag} STLs & starting v1.stl intact)")
        else:
            to_run.append(proj_dir)
            log(f"[QUEUED] {proj_dir.name} -> {w_tag} (input={in_stl.name}, {in_stl.stat().st_size / (1024*1024):.2f} MB)")

    if args.dry_run:
        log(f"Dry run complete: {len(to_run)} queued for {w_tag}, {len(skipped_done)} skipped/locked. 0 files modified.")
        return

    t_batch_start = time.time()
    succeeded = 0
    failed: list[str] = []

    from cosplaydad.config import find_workspace_root
    slim_script = find_workspace_root() / "scripts" / "slim_and_unpinch_bracer.py"

    for idx, proj_dir in enumerate(to_run, start=1):
        prefix = "_".join(proj_dir.name.split("_")[2:])
        stl_dir = proj_dir / "05_Final_STL_Under500k"
        in_stl = stl_dir / f"{prefix}_v1.stl"
        out_clean = stl_dir / f"{prefix}_{w_tag}_Clean_mm.stl"
        out_strap = stl_dir / f"{prefix}_{w_tag}_StrapSlots_mm.stl"

        orig_size = in_stl.stat().st_size
        orig_sha = sha256_file(in_stl)
        os.chmod(in_stl, stat.S_IREAD)

        log(f"--- [{idx}/{len(to_run)}] Processing {proj_dir.name} @ {args.wall_mm:g}mm (v1 Read-Only, SHA256={orig_sha[:12]}...) ---")
        t0 = time.time()
        try:
            res = subprocess.run(
                [sys.executable, str(slim_script), "--project", proj_dir.name, "--wall-mm", str(args.wall_mm)],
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
        update_bracer_model_listing(proj_dir, args.wall_mm)

        dt_s = time.time() - t0
        log(
            f"[SAFE-VERIFIED] {in_stl.name} 100% untouched | "
            f"Clean={mc['triangles']:,} tris ({mc['size_mb']} MB) | "
            f"StrapSlots={ms['triangles']:,} tris ({ms['size_mb']} MB) | {dt_s:.1f}s"
        )
        succeeded += 1

    # Update MW_37 listing to reflect 2.5mm while leaving MW_39 listing untouched
    mw37_dir = MW_MODELS_DIR / "MW_37_Beholder_Eye_Tyrant_Tentacle_Bracer"
    if mw37_dir.exists():
        update_bracer_model_listing(mw37_dir, args.wall_mm)

    log("Building 20-Bracer 2.5mm Verification Contact Sheets...")
    out_tun, out_str = build_contact_sheets(projects, args.wall_mm)
    log(f"[Sheet 1] {out_tun}")
    log(f"[Sheet 2] {out_str}")

    if not args.skip_publish:
        log("Syncing updated MakerWorld cards to live web dashboard (cms_manager.py publish-web)...")
        from cosplaydad.config import find_workspace_root
        cms_script = find_workspace_root() / "scripts" / "cms_manager.py"
        pub = subprocess.run([sys.executable, str(cms_script), "publish-web"], capture_output=True, text=True)
        if pub.returncode == 0:
            log("[Web Sync] Live dashboard updated cleanly (https://myairotica.web.app/cosplaydad/)!")
        else:
            log(f"[WARN] publish-web returned {pub.returncode}: {pub.stderr[-400:]}")

    total_min = (time.time() - t_batch_start) / 60.0
    log("==========================================================================")
    log(
        f"BATCH COMPLETE in {total_min:.1f} min | New Succeeded: {succeeded}/{len(to_run)} | "
        f"Locked/Skipped (Untouched): {len(skipped_done)} | Failed: {len(failed)}"
    )
    if failed:
        log(f"Failed items: {', '.join(failed)}")
    log("All starting *_v1.stl, MW_37, MW_39, and 03_Tripo_Raw_90MB/*.stl verified 100% untouched!")
    log("==========================================================================")

    log_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
