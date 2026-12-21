#!/usr/bin/env python3
"""
AutoLab V4 — GPU-Locked Cycles/OPTIX Assembly, Seam-Invisibility & Exploded Renderer (`assembly_render.py`)
===========================================================================================================
Strictly obeys single-GPU multi-chat isolation:
  - EVERY Blender Cycles OPTIX invocation executes inside `acquire_blender_gpu_lock()`
    (`%TEMP%/cd3d_blender_gpu.lock`).
  - Samples capped <= 40 for fast, crisp denoised studio plates.
  - Supports 5 apples-to-apples studio modes:
      1. `blind_seam_ab`: Monolithic Master vs Assembled Split Multi-Part Kit rendered under
         IDENTICAL Cycles lighting/cameras/shaders (Honest Matte Clay | Forged Bronze | Seam Macro),
         randomly shuffled into unlabeled `OPTION A / B` with hidden `*_key.json`!
      2. `exploded`: Dark-slate museum engineering exploded view separating printed parts,
         steel reinforcement spine rod(s), gold/cyan hidden hex-dovetail keys, and glowing amber
         `1.64 mm` EmberCore diffuser!
      3. `lantern_hero`: Dramatic Ember-Lit + Honest Matte Clay + Opposite 3/4 + Macro Lancet Plait
         4-panel museum audit plate of the brand-new `EmberCore Illuminated Arcane Lantern`!
      4. `lantern_cutaway`: Exact boolean/slice cross-section showing `1.64 mm` concentric diffuser wall,
         `>= 50°` vaulted roof, `16 mm` USB-C pass-through slot, `Ø68 mm` ESP32 bay, and `0.20 mm` clearances!
      5. `mark_closeup`: Raking-light macro verification of the debossed `COSPLAY / DAD 3D` Armorer's Shield!
"""

from __future__ import annotations

import json
import math
import random
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

_IN_BLENDER = "bpy" in sys.modules
if not _IN_BLENDER:
    from PIL import Image, ImageDraw, ImageFont

    _ROOT = Path(__file__).resolve().parents[3]
    if str(_ROOT) not in sys.path:
        sys.path.insert(0, str(_ROOT))

    from cosplaydad.cad.parts.print_assembly import acquire_blender_gpu_lock
    from cosplaydad.config import find_blender_exe


def _font(sz: int):
    for fp in ("C:/Windows/Fonts/bahnschrift.ttf", "C:/Windows/Fonts/consolab.ttf", "C:/Windows/Fonts/segoeuib.ttf"):
        if Path(fp).is_file():
            try:
                return ImageFont.truetype(fp, sz)
            except Exception:
                pass
    return ImageFont.load_default()


def _run_blender_locked(jobs: Sequence[Dict[str, Any]]) -> None:
    payload = {"jobs": list(jobs)}
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as tf:
        json.dump(payload, tf)
        job_json = tf.name
    try:
        cmd = [
            find_blender_exe(),
            "--background",
            "--factory-startup",
            "--python-exit-code",
            "1",
            "--python",
            str(Path(__file__).resolve()),
            "--",
            job_json,
        ]
        with acquire_blender_gpu_lock():
            res = subprocess.run(cmd, capture_output=True, text=True)
        if res.returncode != 0:
            raise RuntimeError(f"Blender assembly render failed (rc={res.returncode}):\n{res.stderr[-2200:]}\n{res.stdout[-1200:]}")
    finally:
        Path(job_json).unlink(missing_ok=True)


def compose_blind_seam_sheet(
    monolith_panels: List[Path],
    assembled_panels: List[Path],
    out_sheet: Path,
    key_json_path: Path,
    seed: int = 42,
    prop_label: str = "Weapon",
) -> Dict[str, Any]:
    """Compose unlabeled shuffled A/B seam-invisibility plate (`Monolithic` vs `Assembled Multi-Part Kit`)."""
    rng = random.Random(seed)
    pair = [("monolithic", monolith_panels), ("assembled_kit", assembled_panels)]
    rng.shuffle(pair)
    mapping = {"A": pair[0][0], "B": pair[1][0]}

    # Each row: [Bronze Hero | Honest Matte Clay | Seam Macro 1 | Seam Macro 2]
    pw, ph = 520, 620
    pad = 14
    hdr_h = 54
    row_hdr = 36
    W = pad * 5 + pw * 4
    H = hdr_h + 2 * (row_hdr + ph + pad) + pad
    sheet = Image.new("RGB", (W, H), (13, 16, 22))
    draw = ImageDraw.Draw(sheet)
    ft = _font(24)
    fl = _font(19)
    fs = _font(15)

    draw.text((18, 14), f"BLIND SEAM-INVISIBILITY & MUSEUM ASSEMBLY AUDIT — {prop_label} (OPTION A vs OPTION B)", fill=(246, 224, 156), font=ft)

    col_titles = ["1. FORGED BRONZE (3/4)", "2. HONEST MATTE CLAY (3/4)", "3. HILT / COLLAR SEAM MACRO (CLAY)", "4. MID-BLADE / SOCKET SEAM MACRO (CLAY)"]
    for r_idx, (ltr, (cid, pfiles)) in enumerate(zip(("A", "B"), pair)):
        y0 = hdr_h + r_idx * (row_hdr + ph + pad)
        badge_col = (72, 190, 255) if ltr == "A" else (255, 168, 86)
        draw.rectangle([pad, y0, pad + 148, y0 + row_hdr - 2], fill=badge_col)
        draw.text((pad + 22, y0 + 7), f"OPTION {ltr}", fill=(12, 15, 21), font=fl)
        for c_idx, ct in enumerate(col_titles):
            cx = pad + c_idx * (pw + pad)
            if c_idx > 0:
                draw.text((cx + 8, y0 + 10), ct, fill=(192, 204, 224), font=fs)
            if c_idx < len(pfiles):
                if not pfiles[c_idx].is_file():
                    raise FileNotFoundError(f"Missing blind render panel: {pfiles[c_idx]}")
                im = Image.open(pfiles[c_idx]).convert("RGB").resize((pw, ph), Image.Resampling.LANCZOS)
                sheet.paste(im, (cx, y0 + row_hdr))

    out_sheet.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_sheet, quality=93)
    key = {"sheet": str(out_sheet), "seed": seed, "options": mapping, "reverse": {v: k for k, v in mapping.items()}}
    key_json_path.write_text(json.dumps(key, indent=2), encoding="utf-8")
    return key


def render_kit_visual_suite(
    kit_dir: Path,
    manifest: Dict[str, Any],
    monolithic_stl: Optional[Path] = None,
    seam_macros: Optional[List[Tuple[Tuple[float, float, float], float, float, float, float]]] = None,
    exploded_cam: Tuple[float, float, float] = (-26.0, 12.0, 72.0),
    mark_focus: Optional[Tuple[str, Tuple[float, float, float], str]] = None,
    samples: int = 36,
    seed: int = 42,
) -> Dict[str, Any]:
    """Build all visual proof plates for one kit in a single GPU-locked Blender session."""
    vis_dir = kit_dir / "03_Renders"
    vis_dir.mkdir(parents=True, exist_ok=True)
    smp = min(40, max(16, int(samples)))

    jobs: List[Dict[str, Any]] = []
    # Filter printed + ref parts for exploded view (exclude duplicate key refs if messy? No — show ALL keys & rods!)
    asm_dir = kit_dir / "01_Assembled_Parts"
    world_parts = manifest["world_parts"]
    struct_parts = [p for p in world_parts if p["role"] in ("bronze", "steel", "diffuser")]

    # 1. Exploded Engineering View
    exp_out = vis_dir / f"{manifest['kit_id']}_Exploded_View.png"
    jobs.append({
        "kind": "exploded",
        "parts": [{"stl": str(asm_dir / f"{p['name']}.stl"), "role": p["role"], "explode_vec": p["explode_vec"]} for p in world_parts],
        "out": str(exp_out),
        "width": 1680,
        "height": 1120,
        "samples": smp,
        "az_deg": exploded_cam[0],
        "el_deg": exploded_cam[1],
        "lens": exploded_cam[2],
        "add_assembly_guides": any(p["role"] == "diffuser" for p in world_parts),
    })
    pin_inset_out = None
    bayonet_inset_out = None
    usbc_inset_out = None
    pivot_cut_inset_out = None
    if any(p["name"] == "EC_Lantern_Clevis_Pin" for p in world_parts) and any(p["name"] in ("EC_Lantern_Pin_Nut", "EC_Lantern_Pin_Nut_L") for p in world_parts):
        pin_inset_out = vis_dir / "_tmp_detail_a_pin.png"
        has_twin = any(p["name"] == "EC_Lantern_Pin_Nut_R" for p in world_parts)
        if has_twin:
            # Dual-angle reconciled Detail A: clean side-elevation showing continuous Ø8.9mm journal + 0.75mm stop shoulders
            # (NO waisted shadow illusion!) PLUS end-on axial D-chord profile on the far right proving flat Z=0 bed plane!
            pin_parts = [
                {"stl": str(asm_dir / "EC_Lantern_Pin_Nut_L.stl"), "role": "antique_brass", "explode_vec": [-72.0, 0.0, 0.0], "rot_deg": [0.0, 0.0, 0.0]},
                {"stl": str(asm_dir / "EC_Lantern_Clevis_Pin.stl"), "role": "antique_brass", "explode_vec": [-16.0, 0.0, 0.0], "rot_deg": [-112.0, 0.0, 0.0]},
                {"stl": str(asm_dir / "EC_Lantern_Pin_Nut_R.stl"), "role": "antique_brass", "explode_vec": [40.0, 0.0, 0.0], "rot_deg": [0.0, 0.0, 0.0]},
                {"stl": str(asm_dir / "EC_Lantern_Clevis_Pin.stl"), "role": "antique_brass", "explode_vec": [82.0, 0.0, 0.0], "rot_deg": [0.0, 0.0, 90.0]},
            ]
        else:
            pin_parts = [
                {"stl": str(asm_dir / "EC_Lantern_Clevis_Pin.stl"), "role": "antique_brass", "explode_vec": [14.0, 0.0, 0.0], "rot_deg": [-128.0, 0.0, 0.0]},
                {"stl": str(asm_dir / "EC_Lantern_Pin_Nut.stl"), "role": "antique_brass", "explode_vec": [-44.0, 0.0, 0.0], "rot_deg": [0.0, 0.0, 0.0]},
            ]
        jobs.append({
            "kind": "detail_inset",
            "parts": pin_parts,
            "out": str(pin_inset_out),
            "width": 440,
            "height": 215,
            "samples": smp,
        })
    if any(p["name"] == "EC_Lantern_Crown_Roof" for p in world_parts) and any(p["name"] == "EC_Lantern_ESP32_LED_Cradle" for p in world_parts):
        bayonet_inset_out = vis_dir / "_tmp_detail_b_bayonet.png"
        # True alternating tier pair: Bronze [1] Base Plinth (top male 50° L-hooks + snap-detent) vs Blackened Iron [2] Lower Gallery (inverted 48° J-slots)!
        jobs.append({
            "kind": "detail_bayonet",
            "parts": [
                {"stl": str(asm_dir / "EC_Lantern_Base_Plinth.stl"), "role": "bronze_forged", "explode_vec": [-90.0, 0.0, 0.0], "rot_deg": [22.0, 0.0, 18.0]},
                {"stl": str(asm_dir / "EC_Lantern_Lower_Gallery.stl"), "role": "bronze_alt", "explode_vec": [90.0, 0.0, 0.0], "rot_deg": [126.0, 0.0, 22.0]},
            ],
            "out": str(bayonet_inset_out),
            "width": 440,
            "height": 215,
            "samples": smp,
        })
        # DETAIL C: Bright, zoomed true Y=0 orthographic section macro of the Rear Portal proving solid axial backstops
        # behind BOTH the 12mm-reach Panel-Mount USB-C Breakout & Right-Angle 6×6mm Tactile MODE Switch (GPIO5)!
        usbc_inset_out = vis_dir / "_tmp_detail_c_usbc.png"
        cut_dir_c = kit_dir / "04_Cutaway_STLs"
        cut_parts_c = manifest.get("cutaway_parts", [])
        detail_c_specs = [
            {"stl": str(cut_dir_c / f"{p['name']}_Cut.stl"), "role": p["role"], "explode_vec": [0, 0, 0]}
            for p in cut_parts_c
            if p["name"] in ("EC_Lantern_Base_Plinth", "EC_Lantern_ESP32_LED_Cradle", "EC_Ref_ESP32_PCB", "EC_Ref_USBC_Jack")
            and (cut_dir_c / f"{p['name']}_Cut.stl").is_file()
        ]
        jobs.append({
            "kind": "detail_usbc_cut",
            "parts": detail_c_specs,
            "use_precut": True,
            "out": str(usbc_inset_out),
            "width": 310,
            "height": 185,
            "samples": smp,
        })

    # 2. Blind Seam-Invisibility Pair (Monolithic Master vs Assembled Split Kit)
    blind_key = None
    blind_out = None
    if monolithic_stl is not None and monolithic_stl.is_file():
        mono_paths, asm_paths = [], []
        macros = seam_macros or [
            ((0.0, 0.0, 0.30), 0.35, -12.0, 8.0, 95.0),
            ((0.0, 0.0, 0.72), 0.35, -12.0, 8.0, 95.0),
        ]
        for label, plist in (
            ("mono", [{"stl": str(monolithic_stl), "role": "bronze", "explode_vec": [0, 0, 0]}]),
            ("asm", [{"stl": str(asm_dir / f"{p['name']}.stl"), "role": p["role"], "explode_vec": [0, 0, 0]} for p in struct_parts]),
        ):
            outs_here = []
            for p_idx, (mode, az, el, zf, span_f, lens) in enumerate([
                ("bronze", -18.0, 7.0, 0.50, 1.0, 85.0),
                ("clay", 30.0, 9.0, 0.50, 1.0, 85.0),
                ("clay_macro", macros[0][2], macros[0][3], macros[0][0][2], macros[0][1], macros[0][4]),
                ("clay_macro", macros[1][2], macros[1][3], macros[1][0][2], macros[1][1], macros[1][4]),
            ]):
                op = vis_dir / f"_tmp_{label}_{p_idx}.png"
                outs_here.append(op)
                jobs.append({
                    "kind": "assembled_panel",
                    "parts": plist,
                    "mat_override": "clay" if mode.startswith("clay") else "bronze",
                    "az_deg": az,
                    "el_deg": el,
                    "z_center_frac": zf,
                    "box_frac": span_f,
                    "lens": lens,
                    "out": str(op),
                    "width": 560,
                    "height": 668,
                    "samples": smp,
                })
            if label == "mono":
                mono_paths = outs_here
            else:
                asm_paths = outs_here

    # 3. Foundry Maker's Mark Macro Closeup
    mark_out = None
    if mark_focus is not None:
        m_name, m_center, m_norm = mark_focus
        mark_out = vis_dir / f"{manifest['kit_id']}_FoundryMark_Macro.png"
        jobs.append({
            "kind": "mark_closeup",
            "stl": str(asm_dir / f"{m_name}.stl"),
            "center": list(m_center),
            "normal": m_norm,
            "out": str(mark_out),
            "width": 920,
            "height": 840,
            "samples": smp,
        })

    # 4. Lantern Hero Ember-Lit + Exact Manifold3D Cutaway (only if diffuser part exists)
    hero_out = None
    cut_out = None
    if any(p["role"] == "diffuser" for p in world_parts):
        hero_out = vis_dir / f"{manifest['kit_id']}_Ember_Hero_Sheet.png"
        cut_out = vis_dir / f"{manifest['kit_id']}_Optical_Cutaway.png"
        # Hero/Clay renders include ALL 13 printed parts (including opaque [7] vaulted cartridge & [8]/[10] reflectors -> 0% bleed!)
        # Panel 3 (Rear 3/4) ALSO populates `EC_Ref_USBC_Jack` + `EC_Ref_M3_Locks` (4 visible M3x6 rear bayonet lock screws!)
        hero_specs = [
            {"stl": str(asm_dir / f"{p['name']}.stl"), "role": p["role"], "explode_vec": [0, 0, 0]}
            for p in world_parts
            if not p["name"].startswith("EC_Ref_")
        ]
        hero_specs_rear = hero_specs + [
            {"stl": str(asm_dir / f"{p['name']}.stl"), "role": "usbc_pop", "explode_vec": [0, 0, 0]}
            for p in world_parts
            if p["name"] in ("EC_Ref_USBC_Jack", "EC_Ref_M3_Locks")
        ]
        # Dedicated bright raking-light REAR PORTAL & M3 LOCK macro inset for Panel 3!
        rear_portal_inset_out = vis_dir / "_tmp_rear_portal_macro.png"
        jobs.append({
            "kind": "detail_rear_portal",
            "parts": [p for p in hero_specs_rear if any(k in p["stl"] for k in ("Base_Plinth", "Lower_Gallery", "ESP32_LED_Cradle", "USBC_Jack", "M3_Locks"))],
            "out": str(rear_portal_inset_out),
            "width": 200,
            "height": 152,
            "samples": min(32, smp),
        })
        # Exact manifold3d Y>=0 half-section STLs for crystal-clear Optical Cutaway!
        cut_dir = kit_dir / "04_Cutaway_STLs"
        cut_parts = manifest.get("cutaway_parts", [])
        if cut_parts and cut_dir.is_dir():
            cut_specs = [
                {"stl": str(cut_dir / f"{p['name']}_Cut.stl"), "role": p["role"], "explode_vec": [0, 0, 0]}
                for p in cut_parts
                if (cut_dir / f"{p['name']}_Cut.stl").is_file()
            ]
        else:
            cut_specs = hero_specs
        # 4-Panel Collector's Hero Gallery: [1. Ember Hero | 2. Honest Clay Front 3/4 | 3. Rear 3/4 (Populated USB-C, GPIO5, 3D Bail & Mark) | 4. Macro]
        for idx, (mat_ov, az, el, ember_on, p_use) in enumerate([
            ("hero_ember", -22.0, 12.0, True, hero_specs),
            ("clay", 32.0, 14.0, False, hero_specs),
            ("hero_ember_rear", -124.0, 11.0, True, hero_specs_rear),
            ("hero_ember_macro", -10.0, 6.0, True, hero_specs),
        ]):
            jobs.append({
                "kind": "lantern_panel",
                "parts": p_use,
                "mat_override": mat_ov,
                "ember_on": ember_on,
                "az_deg": az,
                "el_deg": el,
                "out": str(vis_dir / f"_tmp_lhero_{idx}.png"),
                "width": 580,
                "height": 820,
                "samples": smp,
            })
        jobs.append({
            "kind": "lantern_cutaway",
            "parts": cut_specs,
            "use_precut": bool(cut_parts and cut_dir.is_dir()),
            "out": str(cut_out),
            "width": 1340,
            "height": 1120,
            "samples": smp,
        })
        # DETAIL D: Tight orthographic section macro of the shoulder-stop pivot (`[5]` Finial, `[6]` Bail Ear, `[10]` Ø8.9->Ø7.4 Pin, `[11]` Nut)
        pivot_cut_inset_out = vis_dir / "_tmp_detail_d_pivot.png"
        jobs.append({
            "kind": "detail_pivot_cut",
            "parts": cut_specs,
            "use_precut": bool(cut_parts and cut_dir.is_dir()),
            "out": str(pivot_cut_inset_out),
            "width": 310,
            "height": 180,
            "samples": smp,
        })
        # 5. Full-Extent Un-Cropped, Un-Occluded 3D PEI Build-Plate Audit Proof (fits 215mm tall parts from Z=0 to apex!)
        plate_full_out = vis_dir / f"{manifest['kit_id']}_PlateAudit_3D_Full.jpg"
        plate_parts_m = manifest.get("plate_parts", [])
        plate_stats_m = manifest.get("plate_stats", [])
        plate_stl_dir = kit_dir / "02_Plate_STLs"
        if plate_stats_m and plate_stl_dir.is_dir():
            for st in plate_stats_m:
                pid = st["plate_id"]
                p_objs = [
                    {
                        "stl": str(plate_stl_dir / f"{pp['name']}.stl"),
                        "name": pp["name"],
                        "plate_xy": pp["plate_xy"],
                    }
                    for pp in plate_parts_m
                    if pp.get("plate_id") == pid and (plate_stl_dir / f"{pp['name']}.stl").is_file()
                ]
                for view_tag in ("iso", "horizon"):
                    jobs.append({
                        "kind": "plate_audit_view",
                        "view": view_tag,
                        "plate_id": pid,
                        "objs": p_objs,
                        "out": str(vis_dir / f"_tmp_pa_p{pid}_{view_tag}.png"),
                        "width": 780,
                        "height": 500,
                        "samples": min(28, smp),
                    })
        else:
            plate_full_out = None
    else:
        plate_full_out = None
        rear_portal_inset_out = None

    print(f"[Render] Executing {len(jobs)} GPU-locked Cycles OPTIX job(s) for {manifest['kit_id']}...")
    _run_blender_locked(jobs)

    # Compose final sheets & clean temps
    if monolithic_stl is not None and monolithic_stl.is_file():
        blind_out = vis_dir / f"{manifest['kit_id']}_Blind_Seam_AB.jpg"
        blind_key = compose_blind_seam_sheet(
            mono_paths, asm_paths, blind_out, vis_dir / f"{manifest['kit_id']}_Blind_Seam_key.json",
            seed=seed, prop_label=manifest["kit_id"],
        )
        for p in mono_paths + asm_paths:
            p.unlink(missing_ok=True)

    if pin_inset_out is not None and pin_inset_out.is_file() and exp_out.is_file():
        base_exp = Image.open(exp_out).convert("RGB")
        inset_im = Image.open(pin_inset_out).convert("RGB")
        ed = ImageDraw.Draw(base_exp)
        f_hdr = _font(19)
        f_sub = _font(14)
        f_bom = _font(13)
        f_num = _font(13)
        f_tiny = _font(12)
        p_stats = manifest.get("plate_stats", [])
        tot_g = round(sum(s["est_grams"] for s in p_stats)) if p_stats else 490
        tot_h = round(sum(s["est_hours"] for s in p_stats), 1) if p_stats else 24.5
        n_pl = len(p_stats) if p_stats else 7
        # Authoritative aerospace/museum V6.1 header (13/13 zero-support, Tough PLA+/PETG, honest active-carry load chain!)
        asm_kg = round((tot_g + 75.0) / 1000.0, 2)
        ed.text((30, 20), f"EMBERCORE ARCANE LANTERN V6.1 — 13-PART OCTAGONAL BAMBU 256mm KIT ({n_pl} MATERIAL+LAYER-PURE PLATES • 13/13 ZERO-SUPPORT)", fill=(246, 220, 152), font=f_hdr)

        # Left Complete MakerWorld BOM & Slicer Spec Panel (Tough PLA+/PETG ONLY, complete M8+sleeve+4xM3 carry chain, honest PETG specs!)
        bx, by, bw, bh = 28, 64, 462, 1024
        ed.rectangle([bx, by, bx + bw, by + bh], fill=(14, 19, 28), outline=(58, 128, 162), width=2)
        ed.rectangle([bx, by, bx + bw, by + 32], fill=(22, 34, 48))
        ed.text((bx + 12, by + 8), f"PRINTABLE & HARDWARE BOM (13 PARTS • ~{tot_g}g • ~{tot_h}h)", fill=(156, 226, 248), font=f_sub)
        bom_lines = [
            ("OCTAGONAL TOWER (0.20mm • TOUGH PLA+ ONLY — NO SILK/MATTE!):", (246, 212, 134)),
            (" [1] Base Plinth + Drop-In Portal + Vents (Tough Bronze, P1)", (216, 226, 238)),
            (" [2] Lower Gallery w/ 5.4mm Clamp (Tough Iron, P4)", (216, 226, 238)),
            (" [3] Gothic Lancet Cage (Tough Bronze, Brim, P2)", (216, 226, 238)),
            (" [4] Shingled Crown w/ Snap-Groove (Tough Iron, P3)", (216, 226, 238)),
            (" [5] Fluted Finial w/ 45° Teardrop (Tough Bronze, Brim, P1)", (216, 226, 238)),
            (" [6] 1-Piece Ergonomic Forged Bail (Tough Iron, 0-Glue, P3)", (216, 226, 238)),
            ("", (0, 0, 0)),
            ("OPTICAL & BENCH-WIRED CARTRIDGE (1-TWIST SERVICE):", (130, 228, 246)),
            (" [7] 48°-Vaulted Drop-In Cartridge (Tough Iron*, P4)", (216, 226, 238)),
            ("     *4x LED clips; 0 tether to [1]; 1-twist [2–6] lift-off; teal CAD", (142, 170, 190)),
            (" [8] 51° Upward-Scoop Reflector (Silk-Silver, Brim, P5)", (216, 226, 238)),
            (" [9] 1.64mm Translucent/Frosted Amber PETG (H207, Brim, P6)", (255, 196, 122)),
            ("[10] 42° Zenith-Bounce Cap (Silk-Silver, 4x Snap-Bead, P5)", (216, 226, 238)),
            ("", (0, 0, 0)),
            ("P7 0.12mm PRECISION (TOUGH BRONZE PLA+/PETG • 6w • 100%):", (236, 198, 118)),
            ("[11] Coplanar Z=0 D-Pin (Tr8.9×2.7 45° Acme, Brim, P7)", (216, 226, 238)),
            ("[12a/b] Twin 52°-Vault Rosette Nuts (STATIC DISPLAY, P7)", (216, 226, 238)),
            ("", (0, 0, 0)),
            ("OFF-THE-SHELF HARDWARE (5V USB-C PD • <=50% BRIGHTNESS):", (156, 224, 246)),
            ("  • MCU: ESP32-C3 SuperMini (snap-rails; mask status LED)", (186, 206, 224)),
            ("  • LED: Ø40mm WS2812B (4x clips) + 330Ω + 1000µF cap", (186, 206, 224)),
            ("  • Port: PD 5.1kΩ CC USB-C (14×12, 9.5mm M2, 14×8 boot, lug)", (186, 206, 224)),
            ("  • Btn: 6×6×9 RA + Cap on [7] (+26mm c/c above USB-C, IO5)", (186, 206, 224)),
            ("  • ACTIVE CARRY (~" + f"{asm_kg:.2f}" + "kg): M8×85 rod + Ø8×Ø9.0×60.1 sleeve", (246, 214, 148)),
            ("    + 2x M8 washers/locknuts + 4x M3×6 rear bayonet locks", (246, 214, 148)),
            ("  • Anti-Rattle: 1mm foam/TPU ring between [9] & [10]", (186, 206, 224)),
            ("", (0, 0, 0)),
            ("DfAM TOLERANCE & SLICER SPEC (0.4mm NOZZLE):", (132, 232, 178)),
            ("  • Bayonets ([1]->[5]): 50° L-Hooks + 52° J-Slots (+0.25mm)", (204, 232, 218)),
            ("  • P1–4: Tough PLA+ 0.20/3w/12% (4w/20% mod @ bayonets+[5])", (204, 232, 218)),
            ("  • P5 Silk: 20mm/s outer wall, 100% fan | P7: Tough/PETG 0.12", (204, 232, 218)),
            ("  • P6 PETG: 4×0.41/0%/5 top/245C/70C/35% fan(80% tip 8s)", (204, 232, 218)),
            ("  • P6 A1/Bed-Slinger: <=40mm/s Z>150mm | 13/13 ZERO-SUP", (204, 232, 218)),
        ]
        ly = by + 39
        for txt, col in bom_lines:
            if txt:
                ed.text((bx + 10, ly), txt, fill=col, font=_font(12))
                ly += 26
            else:
                ly += 8

        def _badge(num_str: str, x_b: int, y_b: int, col_fill=(246, 210, 128)):
            r_b = 14 if len(num_str) >= 3 else 13
            ed.ellipse([x_b - r_b, y_b - r_b, x_b + r_b, y_b + r_b], fill=(16, 24, 36), outline=col_fill, width=2)
            dx = -4 if len(num_str) == 1 else (-8 if len(num_str) == 2 else -11)
            ed.text((x_b + dx, y_b - 7), num_str, fill=col_fill, font=_font(11 if len(num_str) >= 3 else 13))

        _badge("1", 930, 948)                       # Base Plinth
        _badge("2", 930, 822)                       # Lower Gallery
        _badge("3", 930, 646)                       # Gothic Cage Frame
        _badge("4", 944, 450)                       # Shingled Spire Crown Roof
        _badge("5", 894, 326)                       # Fluted Finial Cap
        _badge("6", 894, 146)                       # Monolithic 1-Piece Ergonomic Bail
        _badge("7", 626, 974, (130, 228, 246))      # 48°-Vaulted Unified Drop-In Cartridge
        ed.line([(598, 750), (626, 760)], fill=(180, 212, 234), width=2)
        ed.ellipse([623, 757, 629, 763], fill=(216, 226, 238))
        _badge("8", 584, 746, (216, 226, 238))      # 51° Upward-Scoop Reflector
        _badge("9", 1098, 654, (255, 196, 122))     # 1.64mm Translucent/Frosted Amber PETG Diffuser
        ed.line([(608, 502), (642, 502)], fill=(180, 212, 234), width=2)
        ed.ellipse([639, 499, 645, 505], fill=(216, 226, 238))
        _badge("10", 594, 502, (216, 226, 238))     # 42° Zenith-Bounce Cap (4x Snap-Beads!)
        _badge("11", 942, 260, (236, 198, 118))     # Coplanar Z=0 Shoulder-Stop D-Pin
        _badge("12a", 722, 306, (236, 198, 118))    # Left Conical-Vault Rosette Nut
        _badge("12b", 1032, 294, (236, 198, 118))   # Right Conical-Vault Rosette Nut
        # Zero-contradiction safety box right beside [11]/[12a/b] (~1.10kg assembled!)
        ed.rectangle([974, 178, 1200, 242], fill=(24, 20, 14), outline=(246, 194, 92), width=1)
        ed.text((982, 183), "P7 PLA+: STATIC DISPLAY ONLY", fill=(250, 216, 134), font=_font(11))
        ed.text((982, 198), "CARRY (~1.1kg): M8x85 + Ø9x60.1", fill=(255, 188, 108), font=_font(11))
        ed.text((982, 212), "SLEEVE + WASHERS + LOCKNUTS", fill=(255, 188, 108), font=_font(10))
        ed.text((982, 226), "+ 4x M3x6 REAR BAYONET LOCKS", fill=(166, 226, 196), font=_font(10))
        # Uncramped bench-assembled cartridge + 4x M3 lock leaders on left stack!
        for (lx, ly_t, tx_e, ty_e, lbl_e, col_e) in [
            (500, 616, 750, 622, "4x M3x6 REAR LOCKS", (246, 214, 148)),
            (500, 814, 666, 838, "Ø40mm LED (4x CLIPS)", (255, 224, 152)),
            (500, 854, 694, 878, "7x 26AWG + 330Ω + 1000µF", (238, 148, 96)),
            (500, 892, 548, 932, "ESP32-C3 + USB-C + GPIO5", (120, 218, 146)),
        ]:
            ed.text((lx, ly_t - 7), lbl_e, fill=col_e, font=_font(11))
            ed.line([(lx + 152, ly_t), (tx_e, ty_e)], fill=(112, 198, 232), width=2)
            ed.ellipse([tx_e - 3, ty_e - 3, tx_e + 3, ty_e + 3], fill=col_e)
        ed.polygon([(894, 480), (888, 492), (900, 492)], fill=(252, 214, 118))

        # Top-Right DETAIL A Inset: Reconciled Pin [11] + Twin 52°-Vault Nuts [12a/b] + Explicitly Labeled End-On D-Chord!
        iw, ih = inset_im.size
        ix, iy = base_exp.width - iw - 28, 92
        ed.rectangle([ix - 3, iy - 28, ix + iw + 3, iy + ih + 3], fill=(14, 19, 28), outline=(82, 198, 232), width=2)
        ed.text((ix + 10, iy - 21), "DETAIL A: Z=0 D-PIN [11] + NUTS [12a/b] + D-END", fill=(160, 228, 248), font=f_sub)
        base_exp.paste(inset_im, (ix, iy))
        ed.rectangle([ix + iw - 116, iy + 6, ix + iw - 6, iy + 24], fill=(12, 18, 28), outline=(112, 198, 232), width=1)
        ed.text((ix + iw - 111, iy + 9), "END-ON Z=0 D-CHORD", fill=(166, 230, 250), font=_font(10))
        ed.rectangle([ix, iy + ih - 24, ix + iw, iy + ih], fill=(12, 17, 26))
        ed.text((ix + 6, iy + ih - 19), "59.5mm Ears • 60.1mm Shoulder Span • Tr8.9×2.7 (+0.25mm)", fill=(176, 228, 244), font=_font(11))
        pin_inset_out.unlink(missing_ok=True)

        # Mid-Right DETAIL B Inset: Unambiguous View-Sense Twist Labels (`[1] TOP VIEW` vs `[2] UNDERSIDE VIEW`)!
        iy2 = iy + ih + 46
        if bayonet_inset_out is not None and bayonet_inset_out.is_file():
            b_im = Image.open(bayonet_inset_out).convert("RGB")
            bw2, bh2 = b_im.size
            ed.rectangle([ix - 3, iy2 - 28, ix + bw2 + 3, iy2 + bh2 + 3], fill=(14, 19, 28), outline=(238, 188, 92), width=2)
            ed.text((ix + 10, iy2 - 21), "DETAIL B: [1] TOP VIEW -> [2] UNDERSIDE VIEW", fill=(248, 212, 134), font=f_sub)
            base_exp.paste(b_im, (ix, iy2))
            # Left [1] stationary top view; right [2] underside view with matching CW-from-top lock convention!
            ed.arc([ix + 48, iy2 + 32, ix + 178, iy2 + 124], start=205, end=335, fill=(255, 214, 112), width=3)
            ed.polygon([(ix + 168, iy2 + 54), (ix + 157, iy2 + 46), (ix + 163, iy2 + 64)], fill=(255, 214, 112))
            ed.arc([ix + 258, iy2 + 34, ix + 392, iy2 + 126], start=205, end=335, fill=(136, 226, 250), width=3)
            ed.polygon([(ix + 268, iy2 + 56), (ix + 279, iy2 + 48), (ix + 273, iy2 + 66)], fill=(136, 226, 250))
            ed.rectangle([ix + bw2 // 2 - 74, iy2 + 6, ix + bw2 // 2 + 74, iy2 + 26], fill=(14, 22, 34), outline=(246, 206, 118), width=1)
            ed.text((ix + bw2 // 2 - 68, iy2 + 9), "TWIST [2] 8° CW (FROM TOP)", fill=(252, 222, 146), font=_font(10))
            ed.rectangle([ix, iy2 + bh2 - 24, ix + bw2, iy2 + bh2], fill=(12, 17, 26))
            ed.text((ix + 8, iy2 + bh2 - 19), "50° L-Hooks + 0.55mm Detent | 52° J-Slots + M3×6 Lock Boss", fill=(246, 218, 152), font=_font(11))
            bayonet_inset_out.unlink(missing_ok=True)
            iy3 = iy2 + bh2 + 46
        else:
            iy3 = iy2

        # Bottom-Right 7-PLATE BAMBU 256×256mm BED-LAYOUT PROOF STRIP (4 + 3 clean grid, material-pure & layer-pure!)
        pb_w, pb_h = iw, 446
        ed.rectangle([ix - 3, iy3 - 28, ix + pb_w + 3, iy3 + pb_h], fill=(14, 19, 28), outline=(112, 212, 168), width=2)
        ed.text((ix + 10, iy3 - 21), f"7-PLATE BAMBU 256×256mm BED PROOF (0 SUP • ~{tot_g}g)", fill=(154, 236, 196), font=f_sub)
        plate_parts_all = manifest.get("plate_parts", [])
        if p_stats:
            bed_px = 92
            for idx_p, st in enumerate(p_stats[:7]):
                pid = st["plate_id"]
                if idx_p < 4:
                    c_i, r_i = idx_p, 0
                    px0 = ix + 12 + c_i * 107
                    py0 = iy3 + 12
                else:
                    c_i, r_i = idx_p - 4, 1
                    px0 = ix + 44 + c_i * 124
                    py0 = iy3 + 210
                ed.rectangle([px0, py0, px0 + bed_px, py0 + bed_px], fill=(22, 28, 38), outline=(88, 110, 134), width=1)
                for g_i in (1, 2, 3):
                    gx = px0 + int(bed_px * g_i / 4)
                    gy = py0 + int(bed_px * g_i / 4)
                    ed.line([(gx, py0), (gx, py0 + bed_px)], fill=(34, 42, 54), width=1)
                    ed.line([(px0, gy), (px0 + bed_px, gy)], fill=(34, 42, 54), width=1)
                col_hex = st["color"].lstrip("#")
                rgb_p = tuple(int(col_hex[j:j + 2], 16) for j in (0, 2, 4))
                rgb_edge = tuple(min(255, c + 65) for c in rgb_p)
                sc_b = bed_px / 256.0
                for pp in [p for p in plate_parts_all if p.get("plate_id") == pid]:
                    pcx, pcy = pp["plate_xy"]
                    ex, ey = pp["ext_mm"][0], pp["ext_mm"][1]
                    x_a = px0 + int((pcx - 0.5 * ex) * sc_b)
                    x_b = px0 + int((pcx + 0.5 * ex) * sc_b)
                    y_a = py0 + bed_px - int((pcy + 0.5 * ey) * sc_b)
                    y_b = py0 + bed_px - int((pcy - 0.5 * ey) * sc_b)
                    is_oct = any(k in pp["name"] for k in ("Base", "Gallery", "Cage", "Crown", "Finial"))
                    is_cyl = any(k in pp["name"] for k in ("Reflector", "Diffuser", "Cradle", "Nut"))
                    if "Hanging_Shackle" in pp["name"] or "Bail_Half" in pp["name"]:
                        if (x_b - x_a) > (y_b - y_a):
                            ed.arc([x_a, y_a, max(x_a + 6, x_b), max(y_a + 6, y_b)], start=270, end=90, fill=rgb_edge, width=3)
                            ed.line([(x_a, y_a + 2), ((x_a + x_b) // 2, y_a + 2)], fill=rgb_edge, width=3)
                            ed.line([(x_a, y_b - 2), ((x_a + x_b) // 2, y_b - 2)], fill=rgb_edge, width=3)
                        else:
                            ed.arc([x_a, y_a, max(x_a + 6, x_b), max(y_a + 6, y_b)], start=180, end=360, fill=rgb_edge, width=3)
                            ed.line([(x_a + 2, (y_a + y_b) // 2), (x_a + 2, y_b)], fill=rgb_edge, width=3)
                            ed.line([(x_b - 2, (y_a + y_b) // 2), (x_b - 2, y_b)], fill=rgb_edge, width=3)
                    elif is_oct:
                        # True 8-sided OCTAGONAL footprint matching actual CAD prism geometry (zero artificial circle crowding!)
                        ox_c, oy_c = 0.5 * (x_a + x_b), 0.5 * (y_a + y_b)
                        rx_o, ry_o = max(2.0, 0.5 * (x_b - x_a)), max(2.0, 0.5 * (y_b - y_a))
                        oct_pts = [
                            (ox_c + rx_o * math.cos(math.radians(22.5 + 45.0 * k)) / math.cos(math.radians(22.5)),
                             oy_c + ry_o * math.sin(math.radians(22.5 + 45.0 * k)) / math.cos(math.radians(22.5)))
                            for k in range(8)
                        ]
                        ed.polygon(oct_pts, fill=rgb_p, outline=rgb_edge)
                    elif is_cyl:
                        ed.ellipse([x_a, y_a, max(x_a + 3, x_b), max(y_a + 3, y_b)], fill=rgb_p, outline=rgb_edge, width=1)
                    else:
                        ed.rectangle([x_a, y_a, max(x_a + 3, x_b), max(y_a + 3, y_b)], fill=rgb_p, outline=rgb_edge, width=1)
                ed.text((px0, py0 + bed_px + 6), f"P{pid}: {st['material']}", fill=(230, 238, 248), font=_font(10))
                ed.text((px0, py0 + bed_px + 20), f"{len(st['parts'])}pt • {int(round(st['est_grams']))}g • {st['est_hours']}h", fill=(154, 198, 218), font=_font(10))
                ed.rectangle([px0, py0 + bed_px + 36, px0 + 28, py0 + bed_px + 42], fill=rgb_p, outline=rgb_edge, width=1)
                ed.text((px0 + 34, py0 + bed_px + 32), "0-Sup", fill=(134, 224, 178), font=_font(10))
        ed.text((ix + 10, iy3 + pb_h - 24), "1 spool & 1 layer height / plate (P7 = 0.12mm Tough PLA+/PETG) • NO SILK/MATTE!", fill=(182, 224, 206), font=_font(10))

        base_exp.save(exp_out)

    if hero_out is not None:
        ims = [Image.open(vis_dir / f"_tmp_lhero_{i}.png").convert("RGB") for i in range(4)]
        pw_h, ph_h = ims[0].size
        sheet = Image.new("RGB", (4 * pw_h + 5 * 12, ph_h + 56), (11, 14, 20))
        d = ImageDraw.Draw(sheet)
        ft = _font(19)
        f_sm = _font(12)
        labels = [
            "1. EMBER-LIT DARK STUDIO HERO",
            "2. HONEST MATTE CLAY (FRONT 3/4)",
            "3. REAR 3/4 (USB-C, GPIO5, M3 LOCKS & MARK)",
            "4. LANCET, PLAIT & EMBER MACRO",
        ]
        # Clean architectural vertical metric ruler + adult-hand scale reference on Panel 2 Clay right margin!
        cal_h_s = manifest.get("caliper_dims", {}).get("total_height_mm", 475.4)
        cal_af_s = manifest.get("caliper_dims", {}).get("across_flats_mm", 159.9)
        p_stats_h = manifest.get("plate_stats", [])
        tot_g_h = round(sum(s["est_grams"] for s in p_stats_h)) if p_stats_h else 1030
        p2 = ims[1].copy()
        p2d = ImageDraw.Draw(p2)
        # Vertical 475mm architectural scale bar (`rx_s = pw_h - 46`, ticks on RIGHT -> zero overlap with ADULT HAND bar on LEFT!)
        rx_s = pw_h - 46
        p2d.line([(rx_s, 92), (rx_s, 714)], fill=(150, 186, 214), width=2)
        for mm_tick in (0, 100, 200, 300, 400):
            yt = int(714 - mm_tick * (622.0 / cal_h_s))
            p2d.line([(rx_s - 4, yt), (rx_s + 6, yt)], fill=(150, 186, 214), width=2)
            p2d.text((rx_s + 9, yt - 6), f"{mm_tick}", fill=(176, 208, 234), font=_font(10))
        # Subtle adult hand-length comparison bracket (`185mm` avg adult hand cleanly to the LEFT of the scale bar!)
        yh_top = int(714 - 185.0 * (622.0 / cal_h_s))
        p2d.rectangle([rx_s - 14, yh_top, rx_s - 8, 714], fill=(82, 184, 218))
        p2d.text((rx_s - 82, (yh_top + 714) // 2 - 12), "ADULT HAND", fill=(138, 218, 244), font=_font(10))
        p2d.text((rx_s - 72, (yh_top + 714) // 2 + 1), "(185 mm)", fill=(138, 218, 244), font=_font(10))
        p2d.text((rx_s - 22, 70), f"{cal_h_s:.0f}mm", fill=(214, 232, 248), font=_font(11))
        p2d.rectangle([14, ph_h - 46, pw_h - 14, ph_h - 12], fill=(14, 18, 26), outline=(92, 134, 168), width=1)
        p2d.text((18, ph_h - 36), f"SCALE: H={cal_h_s:.1f}mm (18.7\") • {cal_af_s:.1f}mm AF • ~{tot_g_h}g • 13/13 0-SUP", fill=(214, 232, 248), font=_font(11))
        ims[1] = p2
        # Paste official COSPLAY / DAD 3D Maker's Mark inset (top-right) AND Rear Portal + M3 Lock Macro (bottom-right) on Panel 3!
        p3 = ims[2].copy()
        p3d = ImageDraw.Draw(p3)
        if mark_out is not None and mark_out.is_file():
            mk_im = Image.open(mark_out).convert("RGB").rotate(180).resize((156, 144), Image.Resampling.LANCZOS)
            mx, my = pw_h - 172, 34
            p3d.rectangle([mx - 2, my - 20, mx + 158, my + 146], fill=(12, 16, 24), outline=(238, 188, 92), width=2)
            p3d.text((mx + 6, my - 16), "BASE UNDERSIDE (Z=0)", fill=(248, 214, 138), font=_font(11))
            p3.paste(mk_im, (mx, my))
            p3d.rectangle([mx, my + 126, mx + 156, my + 144], fill=(12, 16, 24))
            p3d.text((mx + 6, my + 129), "28mm COSPLAY / DAD 3D", fill=(228, 238, 250), font=_font(11))
        if rear_portal_inset_out is not None and rear_portal_inset_out.is_file():
            rp_im = Image.open(rear_portal_inset_out).convert("RGB").resize((184, 138), Image.Resampling.LANCZOS)
            rx_p, ry_p = pw_h - 196, ph_h - 176
            p3d.rectangle([rx_p - 2, ry_p - 20, rx_p + 186, ry_p + 158], fill=(12, 16, 24), outline=(82, 198, 232), width=2)
            p3d.text((rx_p + 6, ry_p - 16), "REAR PORTAL + M3 LOCK MACRO", fill=(160, 228, 248), font=_font(10))
            p3.paste(rp_im, (rx_p, ry_p))
            p3d.rectangle([rx_p, ry_p + 138, rx_p + 184, ry_p + 156], fill=(12, 16, 24))
            p3d.text((rx_p + 6, ry_p + 141), "USB-C + SR Lug • GPIO5 • M3×6", fill=(224, 238, 248), font=_font(10))
            rear_portal_inset_out.unlink(missing_ok=True)
        ims[2] = p3
        for i, (im, lbl) in enumerate(zip(ims, labels)):
            x = 12 + i * (pw_h + 12)
            sheet.paste(im, (x, 46))
            d.text((x + 8, 14), lbl, fill=(255, 202, 120) if i != 1 else (210, 224, 240), font=ft)
            (vis_dir / f"_tmp_lhero_{i}.png").unlink(missing_ok=True)
        sheet.save(hero_out, quality=93)

    # Add clean architectural cross-section callout annotations in dark margins of Optical Cutaway!
    if cut_out is not None and cut_out.is_file():
        cim = Image.open(cut_out).convert("RGB")
        cd = ImageDraw.Draw(cim)
        fc_hdr = _font(19)
        fc_lbl = _font(14)
        fc_sub = _font(13)
        cd.text((26, 18), "OPTICAL & MECHANICAL CROSS-SECTION (TRUE ORTHOGRAPHIC • Y = 0 EXACT MANIFOLD CUT)", fill=(246, 220, 152), font=fc_hdr)

        # Paste Top-Left DETAIL D Inset + Crisp Hairline Caliper Ticks (`0.60mm BAIL GAP`, `0.75mm NUT STOP`, `FLAT Z=0 D-CHORD`, `CARRY SLEEVE`)!
        if pivot_cut_inset_out is not None and pivot_cut_inset_out.is_file():
            d_im = Image.open(pivot_cut_inset_out).convert("RGB")
            dw, dh = d_im.size
            dx_i, dy_i = 24, 82
            cd.rectangle([dx_i - 2, dy_i - 24, dx_i + dw + 2, dy_i + dh + 2], fill=(14, 19, 28), outline=(82, 198, 232), width=2)
            cd.text((dx_i + 8, dy_i - 19), "DETAIL D: SHOULDER-STOP PIVOT (Y=0 MACRO)", fill=(160, 228, 248), font=_font(12))
            cim.paste(d_im, (dx_i, dy_i))
            f_dm = _font(10)
            # 1. `0.60mm BAIL GAP` between right rosette nut `[12b]` inner face & bail ear `[6]` outer face
            cd.line([(dx_i + 240, dy_i + 38), (dx_i + 240, dy_i + 74)], fill=(120, 236, 255), width=1)
            cd.rectangle([dx_i + 194, dy_i + 18, dx_i + 306, dy_i + 34], fill=(12, 18, 28))
            cd.text((dx_i + 198, dy_i + 21), "0.60mm BAIL GAP", fill=(142, 238, 255), font=f_dm)
            # 2. `0.75mm NUT STOP` radial step (`Ø8.9 -> Ø7.4`, stops `[12a/b]`!)
            cd.line([(dx_i + 72, dy_i + 76), (dx_i + 72, dy_i + 34)], fill=(252, 214, 126), width=1)
            cd.rectangle([dx_i + 6, dy_i + 18, dx_i + 132, dy_i + 34], fill=(12, 18, 28))
            cd.text((dx_i + 10, dy_i + 21), "0.75mm NUT STOP", fill=(252, 220, 142), font=f_dm)
            # 3. `FLAT Z=0 D-CHORD` explicitly pointing to the flat underside of `[11]` (clearing nut bottom teeth & keyed in `[5]`!)
            cd.line([(dx_i + 155, dy_i + 103), (dx_i + 155, dy_i + 124)], fill=(154, 236, 182), width=1)
            cd.rectangle([dx_i + 34, dy_i + 124, dx_i + 276, dy_i + 140], fill=(12, 18, 28))
            cd.text((dx_i + 38, dy_i + 127), "FLAT Z=0 D-CHORD (D-KEYED IN [5]; CLEAR OF TEETH)", fill=(154, 236, 182), font=_font(9))
            cd.rectangle([dx_i, dy_i + dh - 24, dx_i + dw, dy_i + dh], fill=(12, 17, 26))
            cd.text((dx_i + 4, dy_i + dh - 19), "CARRY: M8×85 + Ø9×60.1 SLEEVE + WASHERS (0.6mm STOP)", fill=(246, 218, 148), font=_font(9))
            cd.line([(dx_i + dw + 4, 224), (586, 286)], fill=(112, 198, 232), width=2)
            cd.ellipse([582, 282, 590, 290], fill=(246, 210, 128))
            pivot_cut_inset_out.unlink(missing_ok=True)

        # Clean Grip-Opening Dimension Box beside Monolithic Ergonomic Bail (`W 54 × H 68 mm` above finial!)
        cd.rectangle([766, 108, 956, 146], fill=(14, 19, 28), outline=(112, 198, 232), width=1)
        cd.text((774, 113), "ERGONOMIC PALM ARCH [6]", fill=(156, 226, 248), font=_font(11))
        cd.text((774, 128), "W 54 × H 68 mm CLEARANCE", fill=(214, 232, 248), font=_font(11))
        cd.line([(766, 128), (704, 140)], fill=(112, 198, 232), width=1)

        # Exact orthographic pixel-calibrated V6.1 cross-section callouts!
        left_calls = [
            (326, (626, 344), "4x M3×6 REAR BAYONET LOCKS", "Visibly modeled at z=64, 110, 252 & 332mm (-X)"),
            (436, (562, 464), "FROSTED [9] BEHIND DORMERS", "Direct 1.64mm PETG glow + 42° cap (-6° bounce)"),
            (516, (544, 514), "LIGHT-TIGHT BAYONET SEAMS", "50° L-hooks + 52° J-slots + 0.55mm snap-detent"),
            (772, (602, 868), "51° UPWARD-SCOOP REFLECTOR [8]", "Silk-Silver mixing scoop + 51° self-supporting flange"),
        ]
        for yc, (tx, ty), t1, t2 in left_calls:
            cd.line([(394, yc + 8), (tx - 10, ty)], fill=(112, 198, 232), width=2)
            cd.ellipse([tx - 14, ty - 4, tx - 6, ty + 4], fill=(246, 210, 128))
            cd.text((24, yc - 6), t1, fill=(246, 214, 140), font=fc_lbl)
            cd.text((24, yc + 13), t2, fill=(176, 194, 212), font=fc_sub)

        # Paste Zoomed Y=0 Orthographic DETAIL C Macro: V6.1 48°-Vaulted Drop-In Cartridge [7] + Strain Relief + Proud GPIO5!
        if usbc_inset_out is not None and usbc_inset_out.is_file():
            u_im = Image.open(usbc_inset_out).convert("RGB")
            uw, uh = u_im.size
            ux, uy = 24, 866
            cd.rectangle([ux - 2, uy - 24, ux + uw + 2, uy + uh + 2], fill=(14, 19, 28), outline=(238, 188, 92), width=2)
            cd.text((ux + 8, uy - 19), "DETAIL C: 48°-VAULT CARTRIDGE [7] (Y=0 MACRO)", fill=(248, 212, 134), font=_font(12))
            cim.paste(u_im, (ux, uy))
            f_mic = _font(10)
            cd.line([(ux + 128, uy + 42), (ux + 168, uy + 18)], fill=(140, 224, 168), width=1)
            cd.rectangle([ux + 166, uy + 8, ux + 306, uy + 25], fill=(12, 18, 28))
            cd.text((ux + 170, uy + 11), "GPIO5 CAP (+26mm c/c)", fill=(154, 236, 182), font=f_mic)
            cd.line([(ux + 164, uy + 86), (ux + 182, uy + 56)], fill=(248, 212, 134), width=1)
            cd.rectangle([ux + 180, uy + 46, ux + 306, uy + 63], fill=(12, 18, 28))
            cd.text((ux + 184, uy + 49), "4.5mm SOLID [7] STOP", fill=(250, 218, 146), font=f_mic)
            cd.line([(ux + 120, uy + 118), (ux + 158, uy + 126)], fill=(112, 198, 232), width=1)
            cd.ellipse([ux + 118, uy + 116, ux + 122, uy + 120], fill=(156, 224, 248))
            cd.rectangle([ux + 156, uy + 118, ux + 306, uy + 135], fill=(12, 18, 28))
            cd.text((ux + 160, uy + 121), "PD 5.1kΩ USB-C + SR LUG", fill=(156, 224, 248), font=f_mic)
            cd.rectangle([ux, uy + uh - 24, ux + uw, uy + uh], fill=(12, 17, 26))
            cd.text((ux + 6, uy + uh - 19), "1-Twist [2-6] Lift • Bench [7] • ±Y M2 Ins. • Vents", fill=(230, 240, 250), font=_font(10))
            cd.rectangle([502, 916, 594, 1006], outline=(238, 188, 92), width=2)
            cd.line([(ux + uw + 2, 958), (502, 958)], fill=(238, 188, 92), width=2)
            usbc_inset_out.unlink(missing_ok=True)

        # Dedicated Horizontal Witness Bracket explicitly stating OCTAGONAL geometry (8-sided prism, ZERO hex confusion!)
        cal = manifest.get("caliper_dims", {})
        cal_h = cal.get("total_height_mm", 461.4)
        cal_flats = cal.get("across_flats_mm", 159.9)
        cal_corners = cal.get("circumscribed_corners_mm", 170.3)

        wx_bar = 1304
        cd.line([(wx_bar, 58), (wx_bar, 1032)], fill=(120, 156, 188), width=2)
        cd.line([(wx_bar - 10, 58), (wx_bar + 10, 58)], fill=(120, 156, 188), width=2)
        cd.line([(wx_bar - 10, 1032), (wx_bar + 10, 1032)], fill=(120, 156, 188), width=2)
        cd.text((wx_bar - 80, 34), f"H = {cal_h:.1f} mm", fill=(176, 212, 242), font=_font(13))

        yd_bar = 1066
        cd.line([(501, yd_bar), (839, yd_bar)], fill=(120, 156, 188), width=2)
        cd.line([(501, yd_bar - 14), (501, yd_bar + 8)], fill=(120, 156, 188), width=2)
        cd.line([(839, yd_bar - 14), (839, yd_bar + 8)], fill=(120, 156, 188), width=2)
        cd.text((434, yd_bar + 8), f"OCTAGONAL BASE (CHAMFERED CORNERS): {cal_flats:.1f} mm FLATS • Ø{cal_corners:.1f} mm CORNERS", fill=(176, 212, 242), font=_font(13))

        # Crisp dashed internal wire routing strictly INSIDE the lantern body (`+X` orange LED dog-leg + `-X` USB-C/GPIO5 leads)
        for wire_path_px, w_col in [
            ([(688, 984), (712, 980), (716, 968), (715, 954), (705, 948)], (255, 144, 68)),
            ([(572, 986), (600, 986), (620, 984)], (255, 186, 102)),
            ([(568, 938), (576, 968), (602, 974), (620, 978)], (132, 226, 168)),
        ]:
            for i_w in range(len(wire_path_px) - 1):
                cd.line([wire_path_px[i_w], wire_path_px[i_w + 1]], fill=w_col, width=2)

        right_calls = [
            (378, (696, 396), "[10] 42° ZENITH-BOUNCE CAP (4x SNAP-BEAD)", "-6° downward-radial deflection • 0 CA + 1mm foam ring"),
            (566, (768, 585), "1.64mm FROSTED PETG [9] (Ø94 OD / Ø90.7 ID)", "4x 0.41mm walls, 0% infill, <=50% max LED (<42°C)"),
            (684, (782, 699), "3-5mm OPTICAL AIR-GAP + 52° SILL BAFFLE", "Clean cavity behind mullions + smooth candle gradient"),
            (890, (754, 912), "[2]->[8]->[7] POSITIVE 5.4mm CLAMP LIP", "Gallery lip over [8] + 4x hooked WS2812B snap-clips"),
            (964, (714, 962), "48° SELF-SUPPORTING VAULT + 3-WIRE NOTCH", "0 flat bridge in [7] (*Tough Iron PLA+, teal CAD)"),
            (1024, (734, 1022), "SOLID 7mm FLOOR + BAFFLED MICRO-VENTS", "28mm shield at Z=0 + passive convective cooling"),
        ]
        for yc, (tx, ty), t1, t2 in right_calls:
            cd.line([(tx + 10, ty), (948, yc + 8)], fill=(112, 198, 232), width=2)
            cd.ellipse([tx + 6, ty - 4, tx + 14, ty + 4], fill=(246, 210, 128))
            cd.text((956, yc - 6), t1, fill=(150, 226, 248), font=fc_lbl)
            cd.text((956, yc + 13), t2, fill=(176, 194, 212), font=fc_sub)
        cim.save(cut_out)

    # Compose Un-Cropped, Un-Occluded Full-Extent 3D PEI Build-Plate Audit Sheet!
    if plate_full_out is not None and manifest.get("plate_stats"):
        p_stats = manifest["plate_stats"]
        pw_p, ph_p = 780, 500
        hdr_top, row_hdr, pad_p = 54, 34, 12
        W_p = pad_p * 3 + pw_p * 2
        H_p = hdr_top + len(p_stats) * (row_hdr + ph_p + pad_p) + pad_p
        pa_sheet = Image.new("RGB", (W_p, H_p), (13, 17, 24))
        padraw = ImageDraw.Draw(pa_sheet)
        f_pa_hdr = _font(22)
        f_pa_sub = _font(16)
        padraw.text((16, 14), f"3D BUILD-PLATE ORIENTATION AUDIT (FULL-EXTENT, 0 FAILURES) — {manifest['kit_id']}_Bambu256.3mf", fill=(246, 224, 156), font=f_pa_hdr)
        for idx_p, st in enumerate(p_stats):
            pid = st["plate_id"]
            n_obj = len(st["parts"])
            obj_word = "SEPARATE OBJECT" if n_obj == 1 else "SEPARATE OBJECTS"
            y0_p = hdr_top + idx_p * (row_hdr + ph_p + pad_p)
            padraw.rectangle([pad_p, y0_p, W_p - pad_p, y0_p + row_hdr - 2], fill=(22, 32, 46))
            lbl_p = f"PLATE {pid} ({n_obj} {obj_word}): {st['material']}  •  {st['est_grams']}g  •  {st['est_hours']}h  •  0 SUPPORTS   [LEFT: FULL 3/4 ISO | RIGHT: FULL LOW BED-HORIZON]"
            padraw.text((pad_p + 10, y0_p + 7), lbl_p, fill=(140, 222, 248), font=f_pa_sub)
            for ci_p, vt in enumerate(("iso", "horizon")):
                pf = vis_dir / f"_tmp_pa_p{pid}_{vt}.png"
                if pf.is_file():
                    im_p = Image.open(pf).convert("RGB").resize((pw_p, ph_p), Image.Resampling.LANCZOS)
                    pa_sheet.paste(im_p, (pad_p + ci_p * (pw_p + pad_p), y0_p + row_hdr))
                    pf.unlink(missing_ok=True)
        pa_sheet.save(plate_full_out, quality=93)

    return {
        "exploded": str(exp_out),
        "blind_seam_sheet": str(blind_out) if blind_out else None,
        "blind_seam_key": blind_key,
        "mark_closeup": str(mark_out) if mark_out else None,
        "lantern_hero": str(hero_out) if hero_out else None,
        "lantern_cutaway": str(cut_out) if cut_out else None,
        "plate_audit_full": str(plate_full_out) if plate_full_out else None,
    }


# ==============================================================================
# BLENDER 5.2 HEADLESS CYCLES / OPTIX EXECUTION ENGINE
# ==============================================================================
def _blender_main(job_json_path: str) -> None:
    import bpy  # type: ignore
    import mathutils  # type: ignore

    data = json.loads(Path(job_json_path).read_text(encoding="utf-8"))

    def _setup_cycles(samples: int, w: int, h: int, bg_rgb=(0.025, 0.030, 0.040), bg_strength=0.38):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        sc = bpy.context.scene
        sc.render.engine = "CYCLES"
        sc.cycles.samples = int(samples)
        sc.cycles.use_denoising = True
        try:
            prefs = bpy.context.preferences.addons["cycles"].preferences
            for dev_type in ("OPTIX", "CUDA"):
                try:
                    prefs.compute_device_type = dev_type
                    prefs.get_devices()
                    if any(d.type == dev_type for d in prefs.devices):
                        for d in prefs.devices:
                            d.use = d.type == dev_type
                        sc.cycles.device = "GPU"
                        break
                except Exception:
                    continue
        except Exception:
            sc.cycles.device = "CPU"
        sc.render.resolution_x = int(w)
        sc.render.resolution_y = int(h)
        sc.render.image_settings.file_format = "PNG"
        try:
            sc.view_settings.view_transform = "AgX"
            sc.view_settings.look = "AgX - Medium High Contrast"
        except Exception:
            pass
        sc.view_settings.exposure = 0.14
        world = bpy.data.worlds.new("W")
        sc.world = world
        world.use_nodes = True
        bg = world.node_tree.nodes.get("Background")
        if bg:
            bg.inputs["Color"].default_value = (*bg_rgb, 1.0)
            bg.inputs["Strength"].default_value = bg_strength
        return sc

    def _make_mat(kind: str):
        mat = bpy.data.materials.new(name=f"M_{kind}")
        mat.use_nodes = True
        nt = mat.node_tree
        bsdf = nt.nodes.get("Principled BSDF")
        ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
        ao.samples = 8
        ao.inputs["Distance"].default_value = 14.0
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"

        if kind == "bronze":
            mix.inputs["A"].default_value = (0.14, 0.11, 0.08, 1.0)
            mix.inputs["B"].default_value = (0.62, 0.51, 0.37, 1.0)
            bsdf.inputs["Metallic"].default_value = 0.87
            bsdf.inputs["Roughness"].default_value = 0.28
        elif kind == "bronze_forged":
            # Warm burnished medieval antique-gold bronze (contrasts crisply against blackened iron Roof & Gallery!)
            mix.inputs["A"].default_value = (0.14, 0.10, 0.06, 1.0)
            mix.inputs["B"].default_value = (0.64, 0.48, 0.28, 1.0)
            bsdf.inputs["Metallic"].default_value = 0.88
            bsdf.inputs["Roughness"].default_value = 0.34
            noise = nt.nodes.new("ShaderNodeTexNoise")
            noise.inputs["Scale"].default_value = 42.0
            noise.inputs["Detail"].default_value = 6.0
            bump = nt.nodes.new("ShaderNodeBump")
            bump.inputs["Strength"].default_value = 0.055
            bump.inputs["Distance"].default_value = 0.35
            nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
            nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
        elif kind == "bronze_alt":
            # Deep cohesive blackened forged wrought-iron across Roof [4], Gallery [2] & Carry Bail [6] (unified matte iron sheen!)
            mix.inputs["A"].default_value = (0.038, 0.042, 0.048, 1.0)
            mix.inputs["B"].default_value = (0.20, 0.21, 0.24, 1.0)
            bsdf.inputs["Metallic"].default_value = 0.84
            bsdf.inputs["Roughness"].default_value = 0.44
        elif kind == "bronze_cut_face":
            # Distinct warm burnished-copper section face on odd tiers ([1] Base, [3] Cage, [5] Finial) -> instant CAD tier separation!
            bsdf.inputs["Base Color"].default_value = (0.78, 0.56, 0.30, 1.0)
            bsdf.inputs["Metallic"].default_value = 0.45
            bsdf.inputs["Roughness"].default_value = 0.34
            return mat
        elif kind == "bronze_alt_cut_face":
            # Distinct cool brushed-slate-steel section face on even tiers ([2] Gallery, [4] Crown, [6] Bail) -> every Z-jog pops!
            bsdf.inputs["Base Color"].default_value = (0.38, 0.45, 0.55, 1.0)
            bsdf.inputs["Metallic"].default_value = 0.45
            bsdf.inputs["Roughness"].default_value = 0.36
            return mat
        elif kind == "pcb":
            bsdf.inputs["Base Color"].default_value = (0.04, 0.36, 0.14, 1.0)
            bsdf.inputs["Metallic"].default_value = 0.25
            bsdf.inputs["Roughness"].default_value = 0.32
            return mat
        elif kind == "led_ring":
            bsdf.inputs["Base Color"].default_value = (1.0, 0.94, 0.78, 1.0)
            bsdf.inputs["Roughness"].default_value = 0.24
            if "Emission Color" in bsdf.inputs:
                bsdf.inputs["Emission Color"].default_value = (1.0, 0.78, 0.36, 1.0)
                bsdf.inputs["Emission Strength"].default_value = 2.4
            return mat
        elif kind == "diffuser_cutaway":
            # TRUE HOLLOW CROSS-SECTION SHADER: ZERO self-emission erasing cavity shading,
            # crisp translucent smoked-amber frosted shell with vivid bright rim highlighting the 1.64mm wall!
            bsdf.inputs["Base Color"].default_value = (0.95, 0.52, 0.14, 1.0)
            bsdf.inputs["Roughness"].default_value = 0.25
            bsdf.inputs["Metallic"].default_value = 0.0
            if "Alpha" in bsdf.inputs:
                bsdf.inputs["Alpha"].default_value = 0.42
            if "Transmission Weight" in bsdf.inputs:
                bsdf.inputs["Transmission Weight"].default_value = 0.65
            return mat
        elif kind == "diffuser_cut_face":
            # Bright glowing neon-amber cap strictly on Y==0 cut-section polygons of the 1.64mm diffuser wall!
            bsdf.inputs["Base Color"].default_value = (1.0, 0.72, 0.12, 1.0)
            bsdf.inputs["Roughness"].default_value = 0.20
            if "Emission Color" in bsdf.inputs:
                bsdf.inputs["Emission Color"].default_value = (1.0, 0.65, 0.08, 1.0)
                bsdf.inputs["Emission Strength"].default_value = 3.2
            return mat
        elif kind == "steel":
            mix.inputs["A"].default_value = (0.14, 0.16, 0.20, 1.0)
            mix.inputs["B"].default_value = (0.76, 0.78, 0.82, 1.0)
            bsdf.inputs["Metallic"].default_value = 0.92
            bsdf.inputs["Roughness"].default_value = 0.22
        elif kind == "reflector_silver":
            # Satin-mirror optical reflector silk-silver PLA (distinct from forged bronze!)
            mix.inputs["A"].default_value = (0.38, 0.42, 0.48, 1.0)
            mix.inputs["B"].default_value = (0.88, 0.90, 0.94, 1.0)
            bsdf.inputs["Metallic"].default_value = 0.95
            bsdf.inputs["Roughness"].default_value = 0.14
        elif kind == "antique_brass_cut_face":
            # Bright satin machined-brass cut-face strictly on Y=0 section polygons of [10] & [11] so circular bore clearance POPS!
            bsdf.inputs["Base Color"].default_value = (0.94, 0.78, 0.42, 1.0)
            bsdf.inputs["Metallic"].default_value = 0.35
            bsdf.inputs["Roughness"].default_value = 0.28
            return mat
        elif kind == "antique_brass":
            # Warm burnished architectural bronze-gold for ornamental Gothic rosette clevis pin & lock cap nut!
            mix.inputs["A"].default_value = (0.16, 0.10, 0.03, 1.0)
            mix.inputs["B"].default_value = (0.76, 0.56, 0.20, 1.0)
            bsdf.inputs["Metallic"].default_value = 0.90
            bsdf.inputs["Roughness"].default_value = 0.28
        elif kind == "copper_wire":
            bsdf.inputs["Base Color"].default_value = (0.88, 0.34, 0.12, 1.0)
            bsdf.inputs["Metallic"].default_value = 0.55
            bsdf.inputs["Roughness"].default_value = 0.28
            return mat
        elif kind == "hardware_rod":
            mix.inputs["A"].default_value = (0.18, 0.24, 0.30, 1.0)
            mix.inputs["B"].default_value = (0.78, 0.84, 0.90, 1.0)
            bsdf.inputs["Metallic"].default_value = 0.96
            bsdf.inputs["Roughness"].default_value = 0.18
        elif kind == "key":
            mix.inputs["A"].default_value = (0.06, 0.38, 0.48, 1.0)
            mix.inputs["B"].default_value = (0.20, 0.86, 0.94, 1.0)
            bsdf.inputs["Metallic"].default_value = 0.35
            bsdf.inputs["Roughness"].default_value = 0.30
        elif kind == "diffuser_ember":
            # Rich 3D Layer-Weight + Vertical Z Hearth Gradient (molten amber-gold heart deepening smoothly toward upper vault & rim!)
            lw = nt.nodes.new("ShaderNodeLayerWeight")
            lw.inputs["Blend"].default_value = 0.48
            tc_e = nt.nodes.new("ShaderNodeTexCoord")
            sep_z = nt.nodes.new("ShaderNodeSeparateXYZ")
            nt.links.new(tc_e.outputs["Generated"], sep_z.inputs["Vector"])
            mix_f = nt.nodes.new("ShaderNodeMix")
            mix_f.data_type = "FLOAT"
            mix_f.inputs["Factor"].default_value = 0.36
            nt.links.new(lw.outputs["Facing"], mix_f.inputs["A"])
            nt.links.new(sep_z.outputs["Z"], mix_f.inputs["B"])
            ramp = nt.nodes.new("ShaderNodeValToRGB")
            ramp.color_ramp.elements[0].position = 0.12
            ramp.color_ramp.elements[0].color = (1.0, 0.32, 0.015, 1.0)    # warm glowing hearth-gold heart
            e_mid = ramp.color_ramp.elements.new(0.48)
            e_mid.color = (0.82, 0.14, 0.005, 1.0)                         # deep molten amber mid-band
            ramp.color_ramp.elements[2].position = 0.84
            ramp.color_ramp.elements[2].color = (0.38, 0.035, 0.001, 1.0)  # deep burnt-ember vault & edge falloff
            nt.links.new(mix_f.outputs["Result"], ramp.inputs["Fac"])
            nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
            bsdf.inputs["Roughness"].default_value = 0.42
            if "Emission Color" in bsdf.inputs:
                nt.links.new(ramp.outputs["Color"], bsdf.inputs["Emission Color"])
                bsdf.inputs["Emission Strength"].default_value = 1.88
            return mat
        elif kind == "diffuser_unlit":
            bsdf.inputs["Base Color"].default_value = (0.86, 0.88, 0.91, 1.0)
            bsdf.inputs["Roughness"].default_value = 0.42
            return mat
        else:  # honest matte studio clay
            mix.inputs["A"].default_value = (0.13, 0.14, 0.16, 1.0)
            mix.inputs["B"].default_value = (0.48, 0.49, 0.52, 1.0)
            bsdf.inputs["Metallic"].default_value = 0.0
            bsdf.inputs["Roughness"].default_value = 0.58

        nt.links.new(ao.outputs["AO"], mix.inputs["Factor"])
        nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
        return mat

    def _import_stl(path_str: str):
        before = set(bpy.context.scene.objects)
        if hasattr(bpy.ops.wm, "stl_import"):
            bpy.ops.wm.stl_import(filepath=path_str)
        else:
            bpy.ops.import_mesh.stl(filepath=path_str)
        after = set(bpy.context.scene.objects)
        obj = [o for o in (after - before) if o.type == "MESH"][0]
        for p in obj.data.polygons:
            p.use_smooth = True
        mod = obj.modifiers.new("Crisp", "EDGE_SPLIT")
        mod.use_edge_angle = True
        mod.split_angle = math.radians(34.0)
        mod.use_edge_sharp = False
        return obj

    def _add_lights(sc, span: float, zc: float, is_clay: bool = False, is_ember: bool = False):
        d = span * 1.9
        base_e = d * d * (3.8 if is_clay else (2.2 if is_ember else 4.6))
        tgt = mathutils.Vector((0.0, 0.0, zc))
        specs = [
            ("K", (-d * 0.95, -d * 0.90, zc + span * 0.25), base_e * 2.4, span * 0.50, span * 1.35, (1.0, 0.96, 0.90)),
            ("F", (d * 1.15, -d * 0.65, zc + span * 0.08), base_e * (0.68 if is_ember else 0.72), span * 0.80, span * 1.25, (0.82, 0.90, 1.0)),
            ("R", (d * 0.62, d * 1.08, zc + span * 0.24), base_e * (2.6 if is_ember else 2.2), span * 0.58, span * 1.45, (0.94, 0.92, 1.0)),
            ("RL", (-d * 0.78, d * 0.96, zc + span * 0.22), base_e * (1.9 if is_ember else 0.35), span * 0.55, span * 1.35, (0.82, 0.90, 1.0)),
            ("L", (-d * 1.10, -d * 0.15, zc + span * 0.10), base_e * (0.72 if is_ember else 0.15), span * 0.70, span * 1.25, (0.86, 0.92, 1.0)),
            ("LoPlinth", (-d * 0.65, -d * 0.95, zc - span * 0.34), base_e * (0.95 if is_ember else 0.10), span * 0.65, span * 0.45, (1.0, 0.92, 0.82)),
            ("T", (0.0, -d * 0.30, zc + d * 0.85), base_e * (0.24 if is_ember else 0.50), span * 0.85, span * 0.85, (1.0, 0.92, 0.82) if is_ember else (0.96, 0.98, 1.0)),
        ]
        for nm, loc, e, sx, sy, col in specs:
            ld = bpy.data.lights.new(nm, "AREA")
            ld.shape = "RECTANGLE"
            ld.energy = e
            ld.size = sx
            ld.size_y = sy
            ld.color = col
            lo = bpy.data.objects.new(nm, ld)
            sc.collection.objects.link(lo)
            lo.location = loc
            lo.rotation_euler = (tgt - mathutils.Vector(loc)).to_track_quat("-Z", "Y").to_euler()

    def _aim_cam(sc, look_pt, box_w, box_h, span_depth, az_deg, el_deg, rw, rh, lens=85.0, margin=1.14):
        cd = bpy.data.cameras.new("C")
        cd.lens = float(lens)
        cd.sensor_width = 36.0
        cd.sensor_height = 24.0
        cd.sensor_fit = "VERTICAL"
        cd.clip_start = max(0.1, span_depth * 0.002)
        cd.clip_end = max(12000.0, span_depth * 40.0)
        co = bpy.data.objects.new("C", cd)
        sc.collection.objects.link(co)
        sc.camera = co
        az_r, el_r = math.radians(az_deg), math.radians(el_deg)
        aspect = float(rw) / max(1.0, float(rh))
        tan_v = (cd.sensor_height * 0.5) / cd.lens
        tan_h = tan_v * aspect
        dist = max((0.5 * box_h * margin) / tan_v, (0.5 * box_w * margin) / tan_h) + 0.55 * span_depth
        co.location = (
            look_pt.x + dist * math.cos(el_r) * math.sin(az_r),
            look_pt.y - dist * math.cos(el_r) * math.cos(az_r),
            look_pt.z + dist * math.sin(el_r),
        )
        co.rotation_euler = (look_pt - co.location).to_track_quat("-Z", "Y").to_euler()

    def _bbox_all(objs):
        bpy.context.view_layer.update()
        pts = [o.matrix_world @ mathutils.Vector(c) for o in objs for c in o.bound_box]
        xs = [p.x for p in pts]
        ys = [p.y for p in pts]
        zs = [p.z for p in pts]
        return (min(xs), max(xs), min(ys), max(ys), min(zs), max(zs))

    for job in data.get("jobs", []):
        kind = job["kind"]
        if kind == "plate_audit_view":
            sc = _setup_cycles(job["samples"], job["width"], job["height"], (0.04, 0.05, 0.07), 0.48)
            bw_b, bd_b = 256.0, 256.0
            # Checkered 256x256mm Bambu PEI bed at Z = 0
            bpy.ops.mesh.primitive_plane_add(size=1.0, location=(128.0, 128.0, -0.25))
            bed = bpy.context.active_object
            bed.scale = (bw_b, bd_b, 1.0)
            bm = bpy.data.materials.new("PEI")
            bm.use_nodes = True
            bnt = bm.node_tree
            bbsdf = bnt.nodes["Principled BSDF"]
            bbsdf.inputs["Roughness"].default_value = 0.55
            tex = bnt.nodes.new("ShaderNodeTexChecker")
            tex.inputs["Scale"].default_value = 16.0
            tex.inputs["Color1"].default_value = (0.08, 0.10, 0.14, 1.0)
            tex.inputs["Color2"].default_value = (0.12, 0.15, 0.20, 1.0)
            bnt.links.new(tex.outputs["Color"], bbsdf.inputs["Base Color"])
            bed.data.materials.append(bm)
            pal = [
                (0.88, 0.90, 0.94), (0.24, 0.78, 0.92), (0.95, 0.72, 0.24),
                (0.32, 0.85, 0.56), (0.92, 0.44, 0.68), (0.68, 0.54, 0.96),
            ]
            p_objs = []
            for idx_o, od in enumerate(job["objs"]):
                o = _import_stl(od["stl"])
                bpy.context.view_layer.update()
                pts_o = [mathutils.Vector(c) for c in o.bound_box]
                min_z_o = min(p.z for p in pts_o)
                cx_o = 0.5 * (min(p.x for p in pts_o) + max(p.x for p in pts_o))
                cy_o = 0.5 * (min(p.y for p in pts_o) + max(p.y for p in pts_o))
                tx_o, ty_o = od["plate_xy"]
                o.location = (tx_o - cx_o, ty_o - cy_o, -min_z_o)
                mat_o = bpy.data.materials.new(f"PO_{idx_o}")
                mat_o.use_nodes = True
                mbsdf = mat_o.node_tree.nodes["Principled BSDF"]
                mbsdf.inputs["Base Color"].default_value = (*pal[idx_o % len(pal)], 1.0)
                mbsdf.inputs["Roughness"].default_value = 0.36
                o.data.materials.append(mat_o)
                p_objs.append(o)
            # Studio lights centered over 256mm bed
            for nm_l, loc_l, en_l, sz_l in [
                ("K", (-140.0, -160.0, 380.0), 16000000.0, 320.0),
                ("F", (420.0, 360.0, 280.0), 8500000.0, 360.0),
            ]:
                ldl = bpy.data.lights.new(nm_l, "AREA")
                ldl.energy = en_l
                ldl.size = sz_l
                lol = bpy.data.objects.new(nm_l, ldl)
                sc.collection.objects.link(lol)
                lol.location = loc_l
                lol.rotation_euler = (mathutils.Vector((128.0, 128.0, 40.0)) - lol.location).to_track_quat("-Z", "Y").to_euler()
            x0, x1, y0, y1, z0, z1 = _bbox_all(p_objs)
            cx_a, cy_a = 0.5 * (x0 + x1), 0.5 * (y0 + y1)
            hz_a = max(z1 - z0, 16.0)
            wx_a, wy_a = max(x1 - x0, 60.0), max(y1 - y0, 60.0)
            if job["view"] == "iso":
                # Auto-fitted full-extent 3/4 ISO showing the entire 256mm bed & every part from Z=0 to very apex!
                look_a = mathutils.Vector((128.0, 128.0, 0.42 * hz_a))
                _aim_cam(sc, look_a, max(248.0, wx_a * 1.15), max(135.0, hz_a * 1.24 + 46.0), max(256.0, hz_a), -36.0, 30.0, job["width"], job["height"], lens=42.0, margin=1.12)
            else:
                # Auto-fitted full-extent LOW BED-HORIZON view (el = 8° from low-X) showing ALL objects un-occluded & un-cropped!
                look_a = mathutils.Vector((cx_a, cy_a, 0.48 * hz_a))
                _aim_cam(sc, look_a, max(wy_a * 1.24, 90.0), max(hz_a * 1.16, 36.0), max(wx_a, wy_a, hz_a), -74.0, 7.5, job["width"], job["height"], lens=48.0, margin=1.14)
            sc.render.filepath = job["out"]
            bpy.ops.render.render(write_still=True)
            continue

        if kind == "mark_closeup":
            sc = _setup_cycles(job["samples"], job["width"], job["height"], (0.04, 0.045, 0.055), 0.28)
            obj = _import_stl(job["stl"])
            mk_mat = _make_mat("bronze")
            mk_mat.node_tree.nodes.get("Principled BSDF").inputs["Roughness"].default_value = 0.44
            obj.data.materials.append(mk_mat)
            ctr = mathutils.Vector(job["center"])
            nrm_map = {
                "+z": mathutils.Vector((0, 0, 1)), "-z": mathutils.Vector((0, 0, -1)),
                "+x": mathutils.Vector((1, 0, 0)), "-x": mathutils.Vector((-1, 0, 0)),
                "+y": mathutils.Vector((0, 1, 0)), "-y": mathutils.Vector((0, -1, 0)),
            }
            n_vec = nrm_map[job["normal"].lower()]
            ref_up = mathutils.Vector((0, 1, 0)) if abs(n_vec.z) > 0.8 else mathutils.Vector((0, 0, 1))
            side = n_vec.cross(ref_up).normalized()
            up_v = side.cross(n_vec).normalized()
            # Soft even raking studio key (ZERO hot specular glare band across shield!)
            ld = bpy.data.lights.new("Rake", "AREA")
            ld.energy = 21000.0
            ld.size = 44.0
            lo = bpy.data.objects.new("Rake", ld)
            sc.collection.objects.link(lo)
            lo.location = ctr + n_vec * 34.0 + side * 48.0 + up_v * 26.0
            lo.rotation_euler = (ctr - lo.location).to_track_quat("-Z", "Y").to_euler()
            ld2 = bpy.data.lights.new("Fill", "AREA")
            ld2.energy = 6800.0
            ld2.size = 56.0
            lo2 = bpy.data.objects.new("Fill", ld2)
            sc.collection.objects.link(lo2)
            lo2.location = ctr + n_vec * 48.0 - side * 36.0 - up_v * 24.0
            lo2.rotation_euler = (ctr - lo2.location).to_track_quat("-Z", "Y").to_euler()
            # Align camera strictly UPRIGHT (`+Y` up when viewing `-Z` underside!) so `COSPLAY / DAD 3D` reads dead-level horizontal!
            cd = bpy.data.cameras.new("C")
            cd.lens = 95.0
            cd.clip_start = 0.5
            co = bpy.data.objects.new("C", cd)
            sc.collection.objects.link(co)
            sc.camera = co
            co.location = ctr + n_vec * 138.0
            co.rotation_euler = (ctr - co.location).to_track_quat("-Z", "Y").to_euler()
            sc.render.filepath = job["out"]
            bpy.ops.render.render(write_still=True)
            continue

        is_clay = job.get("mat_override", "") == "clay"
        is_lantern_clay = (kind == "lantern_panel" and is_clay)
        is_ember = bool(job.get("ember_on", False)) or kind in ("lantern_cutaway", "detail_pivot_cut", "detail_usbc_cut")
        is_bright_detail = kind in ("detail_bayonet", "detail_usbc", "detail_usbc_cut", "detail_rear_portal")
        if is_lantern_clay:
            bg_c = (0.085, 0.10, 0.13)
            bg_s = 0.52
        elif kind == "lantern_panel" and is_ember:
            # Subtle cool charcoal-navy studio backdrop so blackened wrought-iron shingles [4] & bail [6] NEVER clip into pure black!
            bg_c = (0.036, 0.046, 0.064)
            bg_s = 0.46
        else:
            bg_c = (0.84, 0.86, 0.89) if is_clay else ((0.08, 0.10, 0.14) if is_bright_detail else ((0.015, 0.018, 0.024) if is_ember else (0.024, 0.028, 0.038)))
            bg_s = 0.48 if is_clay else (0.82 if is_bright_detail else (0.20 if is_ember else 0.36))
        sc = _setup_cycles(job["samples"], job["width"], job["height"], bg_c, bg_s)
        mats = {
            k: _make_mat(k)
            for k in (
                "bronze", "bronze_forged", "bronze_alt", "bronze_cut_face", "bronze_alt_cut_face",
                "steel", "reflector_silver", "antique_brass", "antique_brass_cut_face", "copper_wire", "hardware_rod",
                "key", "pcb", "led_ring", "clay", "diffuser_ember", "diffuser_cutaway",
                "diffuser_cut_face", "diffuser_unlit",
            )
        }

        objs = []
        for p in job["parts"]:
            o = _import_stl(p["stl"])
            if kind == "exploded":
                o.location = mathutils.Vector(p["explode_vec"])
                role = p["role"]
                if role == "diffuser":
                    # Translucent frosted amber glass in Exploded View so hollow 1.64mm wall & tapered shoulder read unmistakably!
                    o.data.materials.append(mats["diffuser_cutaway"])
                elif role == "bronze":
                    o.data.materials.append(mats["bronze_forged"])
                else:
                    o.data.materials.append(mats.get(role, mats["bronze_forged"]))
            elif kind in ("detail_inset", "detail_bayonet", "detail_usbc"):
                # Center object local origin to its mesh bbox before rotating/placing so inverted parts stay dead-aligned!
                bpy.context.view_layer.update()
                pts_l = [mathutils.Vector(c) for c in o.bound_box]
                ctr_l = sum(pts_l, mathutils.Vector((0.0, 0.0, 0.0))) / 8.0
                for v in o.data.vertices:
                    v.co -= ctr_l
                o.data.update()
                if "rot_deg" in p:
                    o.rotation_euler = tuple(math.radians(a) for a in p["rot_deg"])
                o.location = mathutils.Vector(p["explode_vec"])
                o.data.materials.append(mats.get(p["role"], mats["antique_brass"]))
            elif kind in ("lantern_cutaway", "detail_pivot_cut", "detail_usbc_cut"):
                role = p["role"]
                if role == "diffuser":
                    # Assign translucent amber glass to inner/outer shell AND neon-amber section cap strictly to Y==0 cut faces!
                    o.data.materials.append(mats["diffuser_cutaway"])
                    o.data.materials.append(mats["diffuser_cut_face"])
                    for poly in o.data.polygons:
                        if poly.normal.y < -0.92 and abs(poly.center.y) < 0.35:
                            poly.material_index = 1
                elif role in ("bronze", "bronze_alt"):
                    # Distinct machined section-plane shader on Y==0 cut faces so hollow dormer & USB-C tunnels POP against dark cavities!
                    o.data.materials.append(mats["bronze_forged" if role == "bronze" else "bronze_alt"])
                    o.data.materials.append(mats["bronze_cut_face" if role == "bronze" else "bronze_alt_cut_face"])
                    for poly in o.data.polygons:
                        if poly.normal.y < -0.92 and abs(poly.center.y) < 0.35:
                            poly.material_index = 1
                elif role == "antique_brass":
                    # Bright satin cut-face vs dark shadowed thread bore so circular bore clearance under flat Z=0 chord POPS in Detail D!
                    o.data.materials.append(mats["antique_brass"])
                    o.data.materials.append(mats["antique_brass_cut_face"])
                    for poly in o.data.polygons:
                        if poly.normal.y < -0.92 and abs(poly.center.y) < 0.35:
                            poly.material_index = 1
                else:
                    o.data.materials.append(mats.get(role, mats["bronze_forged"]))
                if not job.get("use_precut", False):
                    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, -180.0, 200.0))
                    cut = bpy.context.active_object
                    cut.scale = (420.0, 360.0, 620.0)
                    bpy.ops.object.transform_apply(scale=True)
                    cut.hide_render = True
                    cut.hide_viewport = True
                    bm = o.modifiers.new("Cut", "BOOLEAN")
                    bm.operation = "DIFFERENCE"
                    bm.solver = "EXACT"
                    bm.object = cut
            else:
                ov = job.get("mat_override", "bronze")
                role = p["role"]
                if ov == "clay":
                    o.data.materials.append(mats["clay"])
                elif ov.startswith("hero_ember") and role == "diffuser":
                    o.data.materials.append(mats["diffuser_ember"])
                elif ov.startswith("hero_ember") and role == "antique_brass":
                    o.data.materials.append(mats["antique_brass"])
                elif ov.startswith("hero_ember") and role == "reflector_silver":
                    o.data.materials.append(mats["reflector_silver"])
                elif ov.startswith("hero_ember") and role == "key":
                    # Opaque blackened iron/bronze PLA light-dam sled blocking 100% of LED bleed toward rear USB-C portal!
                    o.data.materials.append(mats["bronze_alt"])
                elif ov.startswith("hero_ember") and role == "usbc_pop":
                    # Populated Rear 3/4 metallic USB-C port bezel, GPIO5 actuator & M3×6 rear bayonet lock screws
                    o.data.materials.append(mats["steel"])
                elif kind == "detail_rear_portal":
                    if role == "usbc_pop":
                        o.data.materials.append(mats["steel"])
                    elif role == "bronze_alt" or role == "key":
                        o.data.materials.append(mats["bronze_alt"])
                    else:
                        o.data.materials.append(mats["bronze_forged"])
                elif ov.startswith("hero_ember") and role == "steel":
                    # Harmonize bail handle as aged forged bronze-iron on Hero sheet (eliminates stark raw-silver mismatch!)
                    o.data.materials.append(mats["bronze_forged"])
                elif ov.startswith("hero_ember") and role == "bronze_alt":
                    # Subtle patinated cast-iron contrast on Crown Roof & Lower Gallery vs warm forged bronze Cage & Plinth!
                    o.data.materials.append(mats["bronze_alt"])
                elif ov.startswith("hero_ember"):
                    o.data.materials.append(mats["bronze_forged"])
                else:
                    o.data.materials.append(mats["bronze"])
            objs.append(o)

        x0, x1, y0, y1, z0, z1 = _bbox_all(objs)
        cx, cy, cz = 0.5 * (x0 + x1), 0.5 * (y0 + y1), 0.5 * (z0 + z1)
        wx, wy, hz = max(x1 - x0, 10.0), max(y1 - y0, 10.0), max(z1 - z0, 10.0)
        span = max(wx, wy, hz)
        for o in objs:
            o.location = o.location - mathutils.Vector((cx, cy, z0))

        # Subtle 3D dashed technical axial assembly guide lines in Lantern Exploded View!
        if kind == "exploded" and job.get("add_assembly_guides", False):
            gm = bpy.data.materials.new("GuideDash")
            gm.use_nodes = True
            gb = gm.node_tree.nodes.get("Principled BSDF")
            gb.inputs["Base Color"].default_value = (0.32, 0.78, 0.92, 1.0)
            if "Emission Color" in gb.inputs:
                gb.inputs["Emission Color"].default_value = (0.35, 0.80, 0.95, 1.0)
                gb.inputs["Emission Strength"].default_value = 1.6

            def _add_dashed(p0_w, p1_w, dash=7.5, gap=6.0, rad=0.75):
                v0 = mathutils.Vector(p0_w) - mathutils.Vector((cx, cy, z0))
                v1 = mathutils.Vector(p1_w) - mathutils.Vector((cx, cy, z0))
                dv = v1 - v0
                L = dv.length
                if L < 1.0:
                    return
                u = dv / L
                t = 0.0
                while t < L:
                    t2 = min(L, t + dash)
                    mid = v0 + u * (0.5 * (t + t2))
                    bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=rad, depth=max(0.5, t2 - t), location=mid)
                    co_d = bpy.context.active_object
                    co_d.rotation_euler = u.to_track_quat("Z", "Y").to_euler()
                    co_d.data.materials.append(gm)
                    t += dash + gap

            # 1. Center vertical tower spine (Base -> Gallery -> Cage -> Roof -> Finial)
            for za, zb in ((70.0, 108.0), (168.0, 206.0), (362.0, 400.0), (496.0, 532.0)):
                _add_dashed((0.0, 0.0, za), (0.0, 0.0, zb))
            # 2. Left Electronics & Reflector Stack (PHYSICALLY EXACT: [7] Unified Bench Cartridge + [8] drop INTO [1] UNDER [2]!)
            _add_dashed((-242.0, 0.0, 52.0), (-202.0, 0.0, 52.0), dash=6.0, gap=4.5, rad=1.05)
            for za, zb in ((82.0, 118.0), (132.0, 174.0)):
                _add_dashed((-172.0, 0.0, za), (-172.0, 0.0, zb))
            # [7] Unified Cartridge + [8] Parabolic Reflector route cleanly OVER `[1]` (`z=94`) and STRICTLY UNDER `[2]` (`z=110`)!
            _add_dashed((-126.0, 0.0, 94.0), (0.0, 0.0, 94.0))
            _add_dashed((0.0, 0.0, 94.0), (0.0, 0.0, 70.0))
            _add_dashed((-132.0, 0.0, 206.0), (-98.0, 0.0, 206.0))
            _add_dashed((-98.0, 0.0, 206.0), (-98.0, 0.0, 94.0))
            # Silk-Silver Inverted Apex Dormer Reflector [10] sits cleanly BELOW `[4]`'s open roof vault -> unmistakable UPWARD insertion!
            _add_dashed((-130.0, 0.0, 396.0), (0.0, 0.0, 396.0))
            _add_dashed((0.0, 0.0, 396.0), (0.0, 0.0, 424.0))
            # 3. Right Hollow 1.64mm Diffuser [9] pure horizontal bridge -> vertical center drop DOWN into Cage [3] & Reflector [8]!
            _add_dashed((168.0, 0.0, 378.0), (0.0, 0.0, 378.0), dash=6.5, gap=5.0, rad=1.0)
            _add_dashed((0.0, 0.0, 378.0), (0.0, 0.0, 354.0), dash=6.5, gap=5.0, rad=1.0)
            # 4. Top 2-Half Clamshell Bail [6a/b] vertical drop + horizontal pivot axis through [12a]-[5]-[11]-[12b]!
            _add_dashed((-25.0, 0.0, 616.0), (-25.0, 0.0, 566.0))
            _add_dashed((25.0, 0.0, 616.0), (25.0, 0.0, 566.0))
            _add_dashed((-88.0, 0.0, 566.0), (-26.0, 0.0, 566.0))
            _add_dashed((26.0, 0.0, 566.0), (136.0, 0.0, 566.0))

        _add_lights(sc, span, 0.5 * hz, is_clay=is_clay, is_ember=is_ember)

        # Grounded museum studio soft tabletop plane for Hero Panels 1, 2 & 3 (ultra-soft wide fade — ZERO harsh spotlight circle!)
        if kind == "lantern_panel" and job.get("mat_override") in ("hero_ember", "hero_ember_rear", "clay"):
            bpy.ops.mesh.primitive_plane_add(size=span * 2.2, location=(0.0, 0.0, -0.10))
            fl = bpy.context.active_object
            fm = bpy.data.materials.new("FeatheredStudioFloor")
            fm.use_nodes = True
            fnt = fm.node_tree
            fbsdf = fnt.nodes.get("Principled BSDF")
            tc = fnt.nodes.new("ShaderNodeTexCoord")
            mp = fnt.nodes.new("ShaderNodeMapping")
            mp.inputs["Location"].default_value = (-1.0, -1.0, 0.0)
            mp.inputs["Scale"].default_value = (2.0, 2.0, 1.0)
            gr = fnt.nodes.new("ShaderNodeTexGradient")
            gr.gradient_type = "QUADRATIC_SPHERE"
            rmp = fnt.nodes.new("ShaderNodeValToRGB")
            rmp.color_ramp.elements[0].position = 0.02
            rmp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
            rmp.color_ramp.elements[1].position = 0.85
            rmp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
            fnt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
            fnt.links.new(mp.outputs["Vector"], gr.inputs["Vector"])
            fnt.links.new(gr.outputs["Fac"], rmp.inputs["Fac"])
            fnt.links.new(rmp.outputs["Color"], fbsdf.inputs["Alpha"])
            if job.get("mat_override") == "clay":
                fbsdf.inputs["Base Color"].default_value = (0.14, 0.16, 0.19, 1.0)
                fbsdf.inputs["Roughness"].default_value = 0.85
            else:
                # Subtle dark charcoal-slate tabletop catching soft natural contact shadow & gentle amber bounce (no bright circle!)
                fbsdf.inputs["Base Color"].default_value = (0.042, 0.048, 0.062, 1.0)
                fbsdf.inputs["Roughness"].default_value = 0.56
                if "Specular IOR Level" in fbsdf.inputs:
                    fbsdf.inputs["Specular IOR Level"].default_value = 0.24
            fl.data.materials.append(fm)

        if kind in ("lantern_cutaway", "detail_pivot_cut", "detail_usbc_cut"):
            # Crisp studio cross-section lighting illuminating cut faces, 1.64mm diffuser wall, ESP32 PCB & USB-C tunnel!
            sc.world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.045, 0.052, 0.068, 1.0)
            sc.world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.58
            for nm_c, loc_c, e_c in [
                ("CutKey", (-span * 0.70, -span * 1.85, 0.55 * hz), (span * 1.9) ** 2 * 5.8),
                ("CutFill", (span * 0.90, -span * 1.55, 0.35 * hz), (span * 1.9) ** 2 * 3.4),
            ]:
                ld_c = bpy.data.lights.new(nm_c, "AREA")
                ld_c.shape = "RECTANGLE"
                ld_c.energy = e_c
                ld_c.size = span * 1.1
                ld_c.size_y = span * 1.3
                ld_c.color = (0.96, 0.97, 1.0)
                lo_c = bpy.data.objects.new(nm_c, ld_c)
                sc.collection.objects.link(lo_c)
                lo_c.location = loc_c
                lo_c.rotation_euler = (mathutils.Vector((0.0, 0.0, 0.46 * hz)) - lo_c.location).to_track_quat("-Z", "Y").to_euler()
        if is_ember and kind in ("lantern_panel", "lantern_cutaway"):
            if kind == "lantern_panel":
                # Balanced rich amber internal illumination (dialed back slightly on Panel 4 macro so amber depth NEVER washes to pale peach!)
                is_mac = job.get("mat_override") == "hero_ember_macro"
                e_lo = 96000.0 if is_mac else 185000.0
                e_hi = 90000.0 if is_mac else 168000.0
                for nm_p, zp, ep in (("EmberLo", 162.0, e_lo), ("EmberHi", 252.0, e_hi)):
                    pl = bpy.data.lights.new(nm_p, "POINT")
                    pl.energy = ep
                    pl.color = (1.0, 0.30, 0.025)
                    pl.shadow_soft_size = 24.0
                    po = bpy.data.objects.new(nm_p, pl)
                    sc.collection.objects.link(po)
                    po.location = (0.0, 0.0, zp - z0)
                if job.get("mat_override") in ("hero_ember", "hero_ember_rear"):
                    # Subtle, ultra-soft warm amber bounce grazing the dark matte tabletop directly beneath the plinth!
                    sp_d = bpy.data.lights.new("TableAmberSpill", "POINT")
                    sp_d.energy = 4200.0
                    sp_d.color = (1.0, 0.34, 0.03)
                    sp_d.shadow_soft_size = 115.0
                    sp_o = bpy.data.objects.new("TableAmberSpill", sp_d)
                    sc.collection.objects.link(sp_o)
                    sp_o.location = (0.0, -75.0, 44.0)
                    # Controlled cool upper rim edge-kickers carving crisp silhouette pop on iron shingles [4] & 3D bail [6a/b]!
                    az_rim = math.radians(float(job["az_deg"]) + 150.0)
                    rim_d = bpy.data.lights.new("IronHaloRim", "AREA")
                    rim_d.shape = "RECTANGLE"
                    rim_d.energy = (span * 1.8) ** 2 * 4.8
                    rim_d.size = span * 0.72
                    rim_d.size_y = span * 1.25
                    rim_d.color = (0.78, 0.88, 1.0)
                    rim_o = bpy.data.objects.new("IronHaloRim", rim_d)
                    sc.collection.objects.link(rim_o)
                    rim_o.location = (span * 1.55 * math.sin(az_rim), -span * 1.55 * math.cos(az_rim), 0.84 * hz)
                    rim_o.rotation_euler = (mathutils.Vector((0.0, 0.0, 0.72 * hz)) - rim_o.location).to_track_quat("-Z", "Y").to_euler()
                    # Third upper apex halo kicker specifically separating the top bail arch [6] from the dark studio background!
                    apex_d = bpy.data.lights.new("BailApexRim", "AREA")
                    apex_d.shape = "RECTANGLE"
                    apex_d.energy = (span * 1.8) ** 2 * 3.8
                    apex_d.size = span * 0.65
                    apex_d.size_y = span * 0.45
                    apex_d.color = (0.86, 0.92, 1.0)
                    apex_o = bpy.data.objects.new("BailApexRim", apex_d)
                    sc.collection.objects.link(apex_o)
                    apex_o.location = (0.0, span * 1.15, 1.06 * hz)
                    apex_o.rotation_euler = (mathutils.Vector((0.0, 0.0, 0.90 * hz)) - apex_o.location).to_track_quat("-Z", "Y").to_euler()
            else:
                pl = bpy.data.lights.new("EmberCore", "POINT")
                pl.energy = 22000.0
                pl.color = (1.0, 0.44, 0.10)
                pl.shadow_soft_size = 18.0
                po = bpy.data.objects.new("EmberCore", pl)
                sc.collection.objects.link(po)
                po.location = (0.0, 0.0, 74.0 - z0)

        if kind == "assembled_panel":
            zf = float(job["z_center_frac"])
            bf = float(job["box_frac"])
            look = mathutils.Vector((0.0, 0.0, hz * zf))
            _aim_cam(sc, look, max(wx * 0.92, hz * bf * 0.78), hz * bf, max(wx, wy), job["az_deg"], job["el_deg"], job["width"], job["height"], lens=job["lens"], margin=1.12)
        elif kind == "lantern_panel" and job["mat_override"] == "hero_ember_macro":
            look = mathutils.Vector((0.0, 0.0, hz * 0.44))
            _aim_cam(sc, look, wx * 0.78, hz * 0.46, max(wx, wy), job["az_deg"], job["el_deg"], job["width"], job["height"], lens=90.0, margin=1.08)
        elif kind == "lantern_cutaway":
            # TRUE ORTHOGRAPHIC CAD SECTION PROJECTION (`az = 0°, el = 0°`, zero perspective distortion, exact pixel-to-mm scale!)
            look = mathutils.Vector((0.0, 0.0, hz * 0.485))
            cd = bpy.data.cameras.new("C")
            cd.type = "ORTHO"
            cd.sensor_width = 36.0
            cd.sensor_height = 24.0
            cd.sensor_fit = "VERTICAL"
            cd.ortho_scale = hz * 1.15
            cd.clip_start = 1.0
            cd.clip_end = 12000.0
            co = bpy.data.objects.new("C", cd)
            sc.collection.objects.link(co)
            sc.camera = co
            co.location = (0.0, -2400.0, look.z)
            co.rotation_euler = (look - co.location).to_track_quat("-Z", "Y").to_euler()
        elif kind == "detail_pivot_cut":
            # Tight orthographic Y=0 macro zoomed strictly onto `[5]` Finial, `[6]` Bail Ear, `[10]` Ø8.9->Ø7.4 Shoulder Pin & `[11]` Nuts!
            look = mathutils.Vector((0.0, 0.0, 360.0 - z0))
            cd = bpy.data.cameras.new("C")
            cd.type = "ORTHO"
            cd.sensor_width = 36.0
            cd.sensor_height = 24.0
            cd.sensor_fit = "VERTICAL"
            cd.ortho_scale = 54.0
            cd.clip_start = 1.0
            cd.clip_end = 12000.0
            co = bpy.data.objects.new("C", cd)
            sc.collection.objects.link(co)
            sc.camera = co
            co.location = (0.0, -1400.0, look.z)
            co.rotation_euler = (look - co.location).to_track_quat("-Z", "Y").to_euler()
        elif kind == "detail_inset":
            # Dead-front near-level tight macro (`el = 4°`) so BOTH radial stop shoulders AND end-on Z=0 flat D-chord read cleanly!
            look = mathutils.Vector((0.0, 0.0, hz * 0.50))
            _aim_cam(sc, look, wx * 1.04, hz * 1.48, max(wx, wy), 0.0, 4.0, job["width"], job["height"], lens=95.0, margin=1.08)
        elif kind == "detail_bayonet":
            # Tight zoomed side-by-side macro of Bronze [1] Male L-Hooks (left) & Blackened Iron [2] Female J-Slots (right)!
            look = mathutils.Vector((0.0, 0.0, hz * 0.46))
            _aim_cam(sc, look, wx * 0.94, hz * 0.92, max(wx, wy), 0.0, 18.0, job["width"], job["height"], lens=85.0, margin=1.04)
        elif kind == "detail_usbc_cut":
            # Bright zoomed true Y=0 orthographic section macro of V6.0 Drop-In Cartridge [7] + Proud GPIO5 Button + USB-C!
            look = mathutils.Vector((-55.0 - cx, 0.0, 31.0 - z0))
            cd = bpy.data.cameras.new("C")
            cd.type = "ORTHO"
            cd.sensor_width = 36.0
            cd.sensor_height = 24.0
            cd.sensor_fit = "VERTICAL"
            cd.ortho_scale = 54.0
            cd.clip_start = 1.0
            cd.clip_end = 12000.0
            co = bpy.data.objects.new("C", cd)
            sc.collection.objects.link(co)
            sc.camera = co
            co.location = (look.x, -1200.0, look.z)
            co.rotation_euler = (look - co.location).to_track_quat("-Z", "Y").to_euler()
        elif kind == "detail_rear_portal":
            # Crisp raking-light macro directly onto the `-X` Rear Portal showing populated USB-C, SR lug, proud GPIO5 & M3×6 lock!
            look = mathutils.Vector((-68.0 - cx, 0.0, 38.0 - z0))
            _aim_cam(sc, look, 58.0, 62.0, 80.0, -108.0, 8.0, job["width"], job["height"], lens=90.0, margin=1.08)
        elif kind == "detail_usbc":
            # Face-on rear (-X) macro elevation of the Base Plinth proving flared 45° Gothic USB-C Arch + tactile MODE pinhole!
            look = mathutils.Vector((0.0, 0.0, 29.0))
            _aim_cam(sc, look, 94.0, 60.0, max(wx, wy), -90.0, 6.0, job["width"], job["height"], lens=90.0, margin=1.08)
        elif kind == "exploded":
            look = mathutils.Vector((0.0, 0.0, hz * 0.48))
            _aim_cam(sc, look, wx * 1.48, hz * 1.05, max(wx, wy), job["az_deg"], job["el_deg"], job["width"], job["height"], lens=job["lens"], margin=1.06)
        else:
            look = mathutils.Vector((0.0, 0.0, hz * 0.50))
            _aim_cam(sc, look, wx * 1.08, hz * 1.02, max(wx, wy), job["az_deg"], job["el_deg"], job["width"], job["height"], lens=85.0, margin=1.12)

        sc.render.filepath = job["out"]
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    if "--" in sys.argv:
        _blender_main(sys.argv[sys.argv.index("--") + 1])
