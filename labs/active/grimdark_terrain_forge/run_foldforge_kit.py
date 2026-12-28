#!/usr/bin/env python3
"""
FoldForge 15-Series AutoLab Harness (`run_foldforge_kit.py`)
============================================================
Standardized build + strict Print-In-Place kinematic sweep + solid-bottom floor PEI check +
single-plate `256x256` fit verification + IP-firewall + underside Foundry Shield +
studio clay `3x2` + `2x2` Folded-vs-Deployed visual verification runner for all 15
FoldForge designs (`F01`–`F15`).

Every FoldForge builder lives cleanly in:
    `labs/active/grimdark_terrain_forge/foldforge_kits/kit_<id>_<slug>.py`
and exposes:
    `build_kit(concept_img: Optional[Path] = None) -> Tuple[mf.Manifold, Dict[str, mf.Manifold], Dict[str, Any]]`
where:
  - `showcase_m` : deployed assembled terrain (walls open at gameplay angle + any drop-in floors seated!)
  - `indiv_map`  : print-bed oriented parts (`*_hinged_*` / `*_foldable_*` for PIP hinged walls,
                   plus any `*_floor_*` / `*_deck_*` / `*_roof_*` / `*_bridge_*` solid-bottom drop-in parts!)
  - `meta`       : MUST include:
      * `"kinematic_sweep"` (`{"kinematic_pass": True, "max_sweep_clash_mm3": 0.0, "folded_thickness_mm": ..., ...}`)
      * `"folded_manifold"` (optional `mf.Manifold` OR `kit_mod.build_folded_manifold()` — rendered automatically in our
        2-panel Folded vs Deployed kinematic verification image so the blind Pro Critic sees BOTH states!)
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import sys
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import trimesh

import cosplaydad  # noqa: F401
from cosplaydad.cad.gpu_lock import acquire_blender_gpu_lock
from cosplaydad.cad.render import render_stl
from cosplaydad.cad.sheets import compose_grid_sheet, open_rgb
from cosplaydad.cad.stl_io import export_watertight_stl
from cosplaydad.cad.terrain_audit import TerrainAuditSpec, audit_terrain_ip_metadata, audit_terrain_stl
from cosplaydad.config import find_drive_root
from cosplaydad.labs.autolab.pipelines import render_audit_bundle
from cosplaydad.labs.autolab.terrain_compiler import verify_underside_foundry_shield

DRIVE_ROOT = find_drive_root()
FOLDFORGE_DIR = DRIVE_ROOT / "Grim Dark" / "09_FoldForge_15_Series"
CONCEPT_DIR = FOLDFORGE_DIR / "00_AI_Concept_Boards"
KITS_CODE_DIR = Path(__file__).resolve().parent / "foldforge_kits"


@dataclass(frozen=True)
class FoldKitSpec:
    kit_id: str
    slug: str
    title: str
    genre: str
    concept_board: str
    expected_balcony_z_mm: Optional[float] = None
    min_balcony_base_mm: float = 40.0
    max_overhang_gt52_pct: float = 3.2
    batch: int = 1


FOLDFORGE_REGISTRY: Dict[str, FoldKitSpec] = {
    # Batch 1 — Gothic & Cathedral Ruins
    "F01": FoldKitSpec("F01", "foldable_cathedral_transept_accordion", "3-Wing Z-Fold Gothic Cathedral Transept", "gothic", "01_Batch1_Gothic_Concepts.jpg", expected_balcony_z_mm=76.2, min_balcony_base_mm=40.0, batch=1),
    "F02": FoldKitSpec("F02", "foldable_gothic_belltower_4wall", "4-Wall Collapsible Gothic Belfry Tower", "gothic", "01_Batch1_Gothic_Concepts.jpg", expected_balcony_z_mm=152.4, min_balcony_base_mm=40.0, batch=1),
    "F03": FoldKitSpec("F03", "foldable_ossarium_arch_gate", "Clamshell Folding Ossuary Gateway Arch", "gothic", "01_Batch1_Gothic_Concepts.jpg", expected_balcony_z_mm=None, batch=1),
    # Batch 2 — Industrial & Sci-Fi Hive
    "F04": FoldKitSpec("F04", "foldable_reactor_manifold_bunker", "Hex-Wrap Folding Reactor Bastion Bunker", "industrial", "02_Batch2_Industrial_Concepts.jpg", expected_balcony_z_mm=52.0, min_balcony_base_mm=40.0, batch=2),
    "F05": FoldKitSpec("F05", "foldable_promethium_gantry_bridge", "3-Span Folding Industrial Gantry Bridge", "industrial", "02_Batch2_Industrial_Concepts.jpg", expected_balcony_z_mm=76.2, min_balcony_base_mm=40.0, batch=2),
    "F06": FoldKitSpec("F06", "foldable_armored_cargo_depot", "Pop-Open Hinged Armored Cargo Depot", "industrial", "02_Batch2_Industrial_Concepts.jpg", expected_balcony_z_mm=60.0, min_balcony_base_mm=40.0, batch=2),
    # Batch 3 — WWI-Gothic Trench Warfare
    "F07": FoldKitSpec("F07", "foldable_trench_firebay_zigzag", "3-Panel Zig-Zag Folding Trench Parapet", "trench", "03_Batch3_Trench_Concepts.jpg", expected_balcony_z_mm=None, batch=3),
    "F08": FoldKitSpec("F08", "foldable_artillery_gun_pit", "4-Wall Folding Concrete Artillery Gun Pit", "trench", "03_Batch3_Trench_Concepts.jpg", expected_balcony_z_mm=None, batch=3),
    "F09": FoldKitSpec("F09", "foldable_trench_bunker_gatehouse", "Bi-Fold Elephant-Iron Trench Redoubt", "trench", "03_Batch3_Trench_Concepts.jpg", expected_balcony_z_mm=56.0, min_balcony_base_mm=40.0, batch=3),
    # Batch 4 — Urban Siege & Brutalist Kill-Zone
    "F10": FoldKitSpec("F10", "foldable_shattered_brick_corner", "Bi-Fold Urban Ruined Brick Corner", "urban", "04_Batch4_Urban_Concepts.jpg", expected_balcony_z_mm=76.2, min_balcony_base_mm=40.0, batch=4),
    "F11": FoldKitSpec("F11", "foldable_brutalist_flak_redoubt", "Twin-Wing Folding Brutalist Flak Bunker", "urban", "04_Batch4_Urban_Concepts.jpg", expected_balcony_z_mm=76.2, min_balcony_base_mm=40.0, batch=4),
    "F12": FoldKitSpec("F12", "foldable_sewer_sluice_overpass", "Hinged Urban Sluice Culvert Overpass", "urban", "04_Batch4_Urban_Concepts.jpg", expected_balcony_z_mm=60.0, min_balcony_base_mm=40.0, batch=4),
    # Batch 5 — Exotic, Dark-Fantasy & Tournament Wildcards
    "F13": FoldKitSpec("F13", "foldable_obsidian_obelisk_shrine", "Triptych Folding Gothic Monolith Shrine", "wildcard", "05_Batch5_Wildcard_Concepts.jpg", expected_balcony_z_mm=None, batch=5),
    "F14": FoldKitSpec("F14", "foldable_fortified_barricade_chain", "4-Link Serpentine Folding Defense Wall", "wildcard", "05_Batch5_Wildcard_Concepts.jpg", expected_balcony_z_mm=None, batch=5),
    "F15": FoldKitSpec("F15", "foldable_wtc_double_deck_citadel", "Bi-Fold Dual-Deck Gothic Bastion Ruin", "wildcard", "05_Batch5_Wildcard_Concepts.jpg", expected_balcony_z_mm=76.2, min_balcony_base_mm=40.0, batch=5),
}


def _load_kit_module(spec: FoldKitSpec):
    mod_path = KITS_CODE_DIR / f"kit_{spec.kit_id.lower()}_{spec.slug}.py"
    if not mod_path.is_file():
        raise FileNotFoundError(f"FoldForge builder script not found: {mod_path}")
    sp = importlib.util.spec_from_file_location(f"foldforge_{spec.kit_id.lower()}", str(mod_path))
    if sp is None or sp.loader is None:
        raise RuntimeError(f"Could not load module from {mod_path}")
    mod = importlib.util.module_from_spec(sp)
    sys.modules[sp.name] = mod
    sp.loader.exec_module(mod)
    return mod


def _check_solid_flat_floor_bottom(stl_path: Path) -> Dict[str, Any]:
    """
    Enforce user's explicit manufacturing rule: drop-in floors/decks MUST have a SOLID dead-flat
    Z=0 PEI underside (ZERO waffle/grate/coffer pockets on the print bottom!).
    """
    m = trimesh.load_mesh(str(stl_path), force="mesh", process=False)
    v = np.asarray(m.vertices, dtype=np.float64)
    f = np.asarray(m.faces, dtype=np.int64)
    zmin = float(v[:, 2].min())
    fv = v[f]
    flat_bot = np.all(fv[:, :, 2] <= zmin + 0.25, axis=1) & (m.face_normals[:, 2] < -0.95)
    z0_area = float(m.area_faces[flat_bot].sum())
    # Estimate top footprint area (faces near Zmax pointing upward)
    zmax = float(v[:, 2].max())
    flat_top = (fv[:, :, 2].mean(axis=1) >= zmax - 1.2) & (m.face_normals[:, 2] > 0.70)
    top_area = max(1.0, float(m.area_faces[flat_top].sum()))
    ratio = z0_area / top_area
    return {
        "z0_area_mm2": round(z0_area, 1),
        "top_area_mm2": round(top_area, 1),
        "solid_bottom_ratio": round(ratio, 3),
        "solid_bottom_pass": bool(ratio >= 0.62 and z0_area >= 600.0),
    }


def _check_single_plate_256_fit(part_stls: List[Tuple[str, Path]]) -> Dict[str, Any]:
    """Verify all printable parts of this kit can pack onto ONE 256x256 Bambu plate (zero AABB overlap!)."""
    dims: List[Tuple[str, float, float, float]] = []
    for name, p in part_stls:
        m = trimesh.load_mesh(str(p), force="mesh", process=False)
        ex, ey, ez = float(m.extents[0]), float(m.extents[1]), float(m.extents[2])
        dims.append((name, ex, ey, ez))
    # Shelf pack inside [5..251] = 246x246 mm safe area (allow 90-deg Z rotation per part!)
    bed_min, bed_max, gap = 5.0, 251.0, 4.0
    ordered = sorted(dims, key=lambda r: max(r[1], r[2]), reverse=True)
    placed: List[Tuple[str, float, float, float, float, float]] = []  # name, dx, dy, cx, cy, rot_deg
    ok = True
    for name, dx0, dy0, dz0 in ordered:
        if dz0 > 246.0:
            ok = False
            break
        found = False
        for rot_deg, (dx, dy) in ((0.0, (dx0, dy0)), (90.0, (dy0, dx0))):
            cand_ys = sorted({bed_min} | {oy + ody * 0.5 + gap for _, _, ody, _, oy, _ in placed})
            for y0 in cand_ys:
                cy = y0 + dy * 0.5
                if cy + dy * 0.5 > bed_max:
                    continue
                cand_xs = sorted({bed_min} | {ox + odx * 0.5 + gap for _, odx, _, ox, _, _ in placed})
                for x0 in cand_xs:
                    cx = x0 + dx * 0.5
                    if cx + dx * 0.5 > bed_max:
                        continue
                    overlap = any(
                        abs(cx - ox) < 0.5 * (dx + odx) + gap - 0.1 and abs(cy - oy) < 0.5 * (dy + ody) + gap - 0.1
                        for _, odx, ody, ox, oy, _ in placed
                    )
                    if not overlap:
                        placed.append((name, dx, dy, cx, cy, rot_deg))
                        found = True
                        break
                if found:
                    break
            if found:
                break
        if not found:
            ok = False
            break
    return {
        "fits_single_256_plate": ok,
        "part_count": len(part_stls),
        "layout": [
            {"name": n, "dx": round(dx, 1), "dy": round(dy, 1), "cx": round(cx, 1), "cy": round(cy, 1), "rot_z": rot}
            for n, dx, dy, cx, cy, rot in placed
        ],
    }


def run_fold_kit(kit_id: str, round_id: str = "r1", samples: int = 28, no_render: bool = False) -> Dict[str, Any]:
    kid = kit_id.upper().strip()
    if kid not in FOLDFORGE_REGISTRY:
        raise ValueError(f"Unknown FoldForge kit {kit_id!r}; choose from {sorted(FOLDFORGE_REGISTRY)}")
    spec = FOLDFORGE_REGISTRY[kid]
    concept_img = CONCEPT_DIR / spec.concept_board
    out_dir = FOLDFORGE_DIR / f"{spec.kit_id}_{spec.slug}" / round_id
    parts_dir = out_dir / "parts"
    parts_dir.mkdir(parents=True, exist_ok=True)

    t0 = time.time()
    mod = _load_kit_module(spec)
    showcase_m, indiv_map, meta = mod.build_kit(concept_img if concept_img.is_file() else None)
    meta = dict(meta or {})
    folded_m = meta.pop("folded_manifold", None)
    if folded_m is None and hasattr(mod, "build_folded_manifold"):
        folded_m = mod.build_folded_manifold()
    build_s = round(time.time() - t0, 2)

    stem = f"{spec.kit_id}_{spec.slug}_{round_id}"
    out_stl = out_dir / f"{stem}.stl"
    export_watertight_stl(
        showcase_m,
        out_stl,
        header=f"@CosplayDad3D FoldForge {spec.kit_id} {spec.slug}".encode("ascii", "ignore")[:78],
        keep_largest_island=False,
        ground_z=True,
    )

    # Note: showcase_m may have elevated solid-bottom drop-in floors (which print flat on PEI!),
    # so we enforce strict overhang QA on EVERY individual printed bed part, and enforce geometry/balcony/playability on showcase!
    has_dropin = any(
        any(tok in pn.lower() for tok in ("floor", "balcony", "deck", "roof", "bridge", "dais", "core", "step"))
        for pn in indiv_map
    )
    showcase_spec = TerrainAuditSpec(
        archetype=spec.slug,
        bed="large",  # Deployed unfolded footprint may be wide (e.g., 300mm serpentine wall!), individual printed parts check 256mm bed!
        allow_multi_body=True,
        support_free_required=not has_dropin,
        max_overhang_gt52_pct=spec.max_overhang_gt52_pct if not has_dropin else 18.0,
        expected_balcony_z_mm=spec.expected_balcony_z_mm,
        min_balcony_base_mm=spec.min_balcony_base_mm,
    )
    showcase_audit = audit_terrain_stl(out_stl, spec=showcase_spec)

    # Export & strictly audit every individual printable part on PEI!
    indiv_audits: Dict[str, Any] = {}
    indiv_paths: Dict[str, str] = {}
    solid_floor_checks: Dict[str, Any] = {}
    shield_verified_any = False
    shield_faces_max = 0

    for pname, pm in indiv_map.items():
        p_stl = parts_dir / f"{pname}.stl"
        is_pip_part = any(tok in pname.lower() for tok in ("hinged", "foldable", "pip", "walls", "chain", "wings"))
        export_watertight_stl(
            pm,
            p_stl,
            header=f"@CosplayDad3D {spec.kit_id} {pname}".encode("ascii", "ignore")[:78],
            keep_largest_island=(not is_pip_part),
            ground_z=True,
        )
        indiv_paths[pname] = str(p_stl)
        p_spec = TerrainAuditSpec(
            archetype=spec.slug,
            bed="standard",  # Every individual part MUST fit 256x256 Bambu bed!
            allow_multi_body=is_pip_part,
            support_free_required=True,
            max_overhang_gt52_pct=spec.max_overhang_gt52_pct,
        )
        pa = audit_terrain_stl(p_stl, spec=p_spec)
        # Solid-bottom PEI check on every drop-in floor/deck/roof/bridge!
        is_floor = any(tok in pname.lower() for tok in ("floor", "balcony", "deck", "roof", "bridge", "dais"))
        if is_floor:
            sfc = _check_solid_flat_floor_bottom(p_stl)
            solid_floor_checks[pname] = sfc
            if not sfc["solid_bottom_pass"]:
                pa["failures"].append(
                    f"Drop-in floor '{pname}' must have solid dead-flat PEI bottom (>=62% area, no grate pockets!), got {sfc['solid_bottom_ratio']:.2f}"
                )
                pa["terrain_pass"] = False
        indiv_audits[pname] = pa

        sh = verify_underside_foundry_shield(p_stl)
        if sh["verified"]:
            shield_verified_any = True
        shield_faces_max = max(shield_faces_max, int(sh["carved_faces"]))

    # Also check showcase underside shield if single-part
    if not shield_verified_any:
        sh_s = verify_underside_foundry_shield(out_stl)
        shield_verified_any = bool(sh_s["verified"])
        shield_faces_max = max(shield_faces_max, int(sh_s["carved_faces"]))

    # Enforce kinematic sweep pass + single-plate 256x256 packing + IP firewall!
    kin = dict(meta.get("kinematic_sweep") or {})
    kin_pass = bool(kin.get("kinematic_pass", False)) and float(kin.get("max_sweep_clash_mm3", 999.0)) <= 1e-4
    plate_fit = _check_single_plate_256_fit([(k, Path(v)) for k, v in indiv_paths.items()])
    ip_rep = audit_terrain_ip_metadata(spec.title, description=f"Original PIP foldable {spec.genre} tabletop terrain")

    extra_failures: List[str] = []
    if not kin_pass:
        extra_failures.append(f"Kinematic sweep FAILED or missing: {kin}")
    if not plate_fit["fits_single_256_plate"]:
        extra_failures.append("Parts do NOT fit onto ONE single 256x256 Bambu plate!")
    if not shield_verified_any:
        extra_failures.append(f"Underside COSPLAY/DAD 3D Foundry Shield not verified (max faces={shield_faces_max})")
    if not ip_rep["ip_clean"]:
        extra_failures.append(f"IP Firewall violations: {ip_rep['violations']}")

    all_parts_pass = all(a["terrain_pass"] for a in indiv_audits.values()) if indiv_audits else False
    overall_pass = bool(showcase_audit["terrain_pass"] and all_parts_pass and not extra_failures)

    print(
        f"\n==================== {spec.kit_id}_{spec.slug} [{round_id}] ====================\n"
        f"BUILD {build_s:.2f}s | PASS={overall_pass} | dims={showcase_audit['dims_mm']}mm | "
        f"kin_pass={kin_pass} (clash={kin.get('max_sweep_clash_mm3')}mm3, folded={kin.get('folded_thickness_mm')}mm) | "
        f"1plate={plate_fit['fits_single_256_plate']} | shield={shield_verified_any} ({shield_faces_max}f) | "
        f"est_pla={showcase_audit['est_terrain_pla_g']}g"
    )
    if showcase_audit.get("balcony_fit"):
        print(f"  balcony_fit={showcase_audit['balcony_fit']}")
    for pname, pa in indiv_audits.items():
        print(
            f"  PART {pname:34s}: pass={pa['terrain_pass']} dims={pa['dims_mm']} "
            f"isl={pa['qa']['islands']} ov52={pa['overhang_pct_gt52']}% fails={pa['failures']}"
        )
    if solid_floor_checks:
        print(f"  SOLID FLOOR CHECKS: {solid_floor_checks}")
    if showcase_audit["failures"] or extra_failures:
        print(f"  FAILURES: {showcase_audit['failures'] + extra_failures}")

    render_info: Optional[Dict[str, Any]] = None
    kin_sheet_path: Optional[str] = None
    if not no_render:
        print(f"  Rendering 3x2 deployed studio clay + underside shield audit sheet ({samples} samples)...")
        render_info = render_audit_bundle(
            out_stl,
            out_dir,
            domain="terrain",
            stem=stem,
            title=f"{spec.kit_id}: {spec.title} — {round_id.upper()} (FoldForge Series)",
            samples=samples,
        )
        # Also render Folded vs Deployed 2-panel verification sheet if folded_manifold provided!
        if folded_m is not None and not folded_m.is_empty():
            folded_stl = out_dir / f"{stem}_FOLDED.stl"
            export_watertight_stl(folded_m, folded_stl, header=b"@CosplayDad3D FoldForge Folded State", keep_largest_island=False, ground_z=True)
            p_f1 = out_dir / f"{stem}_kin_01_folded_34.png"
            p_f2 = out_dir / f"{stem}_kin_02_folded_top.png"
            with acquire_blender_gpu_lock():
                render_stl(folded_stl, p_f1, preset="terrain_clay", width=900, height=900, samples=max(20, samples - 4), azim_deg=-38.0, elev_deg=22.0)
                render_stl(folded_stl, p_f2, preset="terrain_clay", width=900, height=900, samples=max(20, samples - 4), azim_deg=0.0, elev_deg=86.0)
            p_ks = out_dir / f"{stem}_kinematic_fold_verify_2x2.jpg"
            compose_grid_sheet(
                [
                    ("1. DEPLOYED GAMEPLAY HERO (3/4)", open_rgb(Path(render_info["hero_34"]))),
                    ("2. FOLDED TRAVEL STATE (3/4)", open_rgb(p_f1)),
                    ("3. FOLDED TOP-DOWN ENVELOPE (Flat Pack!)", open_rgb(p_f2)),
                    ("4. UNDERSIDE Z=0 (Shield & Solid Floor Check)", open_rgb(Path(render_info["underside_shield"]))),
                ],
                p_ks,
                cols=2,
                tile_size=(600, 600),
                title=f"{spec.kit_id}: {spec.title} — Folded vs Deployed Kinematic Proof ({round_id.upper()})",
            )
            kin_sheet_path = str(p_ks)
            print(f"  Kinematic Sheet: {kin_sheet_path}")
        print(f"  Audit Sheet    : {render_info['audit_sheet']}")

    summary = {
        "kit": asdict(spec),
        "round": round_id,
        "build_s": build_s,
        "terrain_pass": overall_pass,
        "stl": str(out_stl),
        "concept_img": str(concept_img) if concept_img.is_file() else None,
        "individual_stls": indiv_paths,
        "showcase_audit": showcase_audit,
        "individual_audits": indiv_audits,
        "solid_floor_checks": solid_floor_checks,
        "single_plate_fit": plate_fit,
        "kinematic_sweep": kin,
        "shield_verified": shield_verified_any,
        "shield_faces_max": shield_faces_max,
        "ip_audit": ip_rep,
        "extra_failures": extra_failures,
        "render": render_info,
        "kinematic_sheet": kin_sheet_path,
        "meta": meta,
    }
    (out_dir / f"{stem}_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


def main(argv: Optional[list[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="FoldForge 15-Series Print-In-Place Foldable Terrain Runner")
    ap.add_argument("--kit", required=True, help="Kit ID (F01..F15)")
    ap.add_argument("--round", default="r1", help="Round tag (r1, r2, r3...)")
    ap.add_argument("--samples", type=int, default=28, help="Cycles samples")
    ap.add_argument("--no-render", action="store_true", help="Fast CAD+QA check only (skip Blender)")
    args = ap.parse_args(argv)
    res = run_fold_kit(args.kit, round_id=args.round, samples=args.samples, no_render=args.no_render)
    return 0 if res["terrain_pass"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
