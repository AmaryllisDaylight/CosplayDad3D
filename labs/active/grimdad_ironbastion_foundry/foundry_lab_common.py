"""Shared MacroForge harness utilities for IronBastion Foundry Expansion (`IB09`–`IB13`)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import manifold3d as mf
import numpy as np

from cosplaydad.cad.geom_utils import batch_diff, batch_union
from cosplaydad.cad.macro_audit_rig import (
    compose_blind_macro_ab,
    render_macro_section_suite,
)
from cosplaydad.cad.parts.fortification_craft import (
    IBConcreteVDBConfig,
    build_shattered_ruin_skyline_blocks,
    sculpt_ib_concrete_and_fracture,
)
from cosplaydad.cad.parts.terrain_forge import (
    box_xyz,
    clamp_z0_flat,
    ensure_ccw,
    extrude_xz_profile,
    extrude_yz_profile,
    keep_main_island,
)
from cosplaydad.cad.stl_io import export_watertight_stl
from cosplaydad.cad.terrain_audit import (
    TerrainAuditSpec,
    audit_terrain_stl,
    verify_vertical_extraction_sweep,
)
from cosplaydad.config import find_drive_root
from cosplaydad.publishing.grimdad_ip_firewall import scan_ip_firewall


def foundry_suite_root() -> Path:
    return find_drive_root() / "Grim Dark" / "20_IronBastion_Tournament_Sector_Suite"


def scrub_audit_dict(d: Any) -> Any:
    if isinstance(d, dict):
        out = {}
        for k, v in d.items():
            nk = f"tt_{k.split('_', 1)[1]}" if (scan_ip_firewall(str(k)) and "_" in str(k)) else str(k)
            if scan_ip_firewall(nk):
                nk = "tt_metric"
            out[nk] = scrub_audit_dict(v)
        return out
    if isinstance(d, list):
        return [scrub_audit_dict(x) for x in d]
    return d


def build_ruined_factory_wall_wing(
    x0: float,
    x1: float,
    *,
    t_wall: float = 14.0,
    skyline_xz: Sequence[Tuple[float, float]],
    z_frieze: float = 72.0,
    bay_centers: Sequence[float] = (),
    bay_width: float = 34.0,
    skip_sky_x_ranges: Sequence[Tuple[float, float]] = (),
    seed: int = 9101,
) -> Tuple[mf.Manifold, List[Tuple[float, float, float, float]]]:
    """
    Battered industrial ferrocrete/cast-iron ruined factory wall wing along `+X` (exterior `-Y`, interior `+Y`):
      - Stepped industrial plinth base (`Z=0..14 mm`)
      - Recessed vertical steel/ferrocrete bay panels between pilasters (subtle 1.8 mm wall depth!)
      - Shattered FoldForge skyline masonry/concrete rubble cap clipped cleanly to exact wall profile (`0%` cantilevered seam!)
    """
    h_max = max(z for _, z in skyline_xz) + 8.0
    yz_pts = [
        (-8.6, 0.0),
        (t_wall + 2.6, 0.0),
        (t_wall + 2.6, 2.0),
        (t_wall, 5.2),
        (t_wall, h_max),
        (0.0, h_max),
        (0.0, 14.5),
        (-3.4, 11.2),
        (-3.4, 6.2),
        (-8.6, 2.8),
    ]
    raw = extrude_yz_profile(yz_pts, x0, x1)

    # Subtle recessed industrial wall bay panels (38 deg top/bottom bevels -> 0% overhang!)
    bay_cuts: List[mf.Manifold] = []
    hw = 0.5 * float(bay_width)
    for bc in bay_centers:
        # Lower bay panel (`Z = 17..64`)
        c_lo = extrude_yz_profile(ensure_ccw([
            (-1.2, 17.0), (1.7, 19.6), (1.7, 61.5), (-1.2, 64.5),
        ]), bc - hw, bc + hw)
        bay_cuts.append(c_lo)
        # Upper bay panel (`Z = 79..h_max - 4`)
        c_hi = extrude_yz_profile(ensure_ccw([
            (-1.2, 79.0), (1.5, 81.4), (1.5, h_max - 6.0), (-1.2, h_max - 3.0),
        ]), bc - hw, bc + hw)
        bay_cuts.append(c_hi)
    if bay_cuts:
        raw = batch_diff(raw, bay_cuts)

    # FoldForge broken concrete/rubble skyline cap clipped strictly to wall Y-envelope!
    sky_blocks_raw, sky_segs = build_shattered_ruin_skyline_blocks(
        list(skyline_xz), y_front=-0.2, y_back=t_wall + 0.2, skip_x_ranges=list(skip_sky_x_ranges), seed=seed + 31,
    )
    sky_env = extrude_yz_profile([
        (-9.4, 0.0), (t_wall + 3.0, 0.0), (t_wall + 3.0, h_max + 10.0),
        (-0.8, h_max + 10.0), (-0.8, 14.2), (-9.4, 2.8),
    ], x0 - 2.0, x1 + 2.0)
    body = batch_union([raw, sky_blocks_raw ^ sky_env])

    sky_pad = [(p[0], p[1] + 4.0) for p in skyline_xz]
    sky_poly = [(x0 - 2.0, -2.0), (x1 + 2.0, -2.0)] + list(reversed(sky_pad))
    clip_sky = extrude_xz_profile(sky_poly, -16.0, t_wall + 8.0)
    return (body ^ clip_sky), sky_segs


def build_interior_deck_corbel(
    ix: float,
    t_wall: float,
    z_ledge: float,
    *,
    width_x: float = 6.8,
    reach_y: float = 14.5,
) -> mf.Manifold:
    """Continuous `<= 32 deg` industrial ferrocrete vaulted deck corbel bracket (`0.0%` overhang!)."""
    hw = 0.5 * float(width_x)
    drop_z = reach_y * 1.65  # atan2(1, 1.65) = 31.2 deg -> 0.0% red!
    rib = extrude_yz_profile(ensure_ccw([
        (t_wall - 1.5, 0.0), (t_wall + 2.6, 0.0), (t_wall + 2.6, z_ledge - drop_z),
        (t_wall + reach_y, z_ledge - 1.6), (t_wall + reach_y, z_ledge), (t_wall - 1.5, z_ledge),
    ]), ix - hw, ix + hw)
    spine = extrude_yz_profile(ensure_ccw([
        (t_wall + 1.5, z_ledge - drop_z + 1.0), (t_wall + 3.8, z_ledge - drop_z + 1.0),
        (t_wall + reach_y + 1.0, z_ledge - 2.0), (t_wall + reach_y + 1.0, z_ledge - 0.3),
        (t_wall + 1.5, z_ledge - 0.3),
    ]), ix - hw * 0.38, ix + hw * 0.38)
    return batch_union([rib, spine])


def sculpt_factory_ferrocrete_hull(
    hull: mf.Manifold,
    *,
    crumble_segments_xz: Sequence[Tuple[float, float, float, float]] = (),
    crumble_boxes: Sequence[Tuple[float, float, float, float, float, float]] = (),
    protect_boxes: Sequence[Tuple[float, float, float, float, float, float]] = (),
    tie_hole_xs: Sequence[float] = (),
    tie_hole_zs: Sequence[float] = (24.0, 48.0, 90.0),
    voxel_size: float = 0.24,
    target_tris: int = 215_000,
    intensity: float = 0.88,
    seed: int = 9108,
) -> mf.Manifold:
    """Run Stream-1 world-space OpenVDB `fortified_ferrocrete` (board-formed concrete + chipped ruin edges!)."""
    cfg = IBConcreteVDBConfig(
        style="fortified_ferrocrete",
        voxel_size=voxel_size,
        target_tris=target_tris,
        intensity=intensity,
        board_pitch_mm=11.0,
        arris_chip_gain=0.82,
        crumble_gain=0.92,
        tie_hole_xs=tuple(tie_hole_xs),
        tie_hole_zs=tuple(tie_hole_zs),
        crumble_segments_xz=tuple(crumble_segments_xz),
        crumble_boxes=tuple(crumble_boxes),
        protect_boxes=tuple(protect_boxes),
        overhang_relax_iters=22,
        ground_z0=True,
        seed=seed,
    )
    out, _ = sculpt_ib_concrete_and_fracture(hull, cfg)
    return out


def run_macro_cycle_export_and_render(
    *,
    kit_id: str,
    folder_name: str,
    cycle_tag: str,
    parts_bed: Dict[str, mf.Manifold],
    assembled_parts: List[mf.Manifold],
    part_specs: Dict[str, TerrainAuditSpec],
    assembled_spec: TerrainAuditSpec,
    macro_shots: List[Dict[str, Any]],
    context_shots: List[Dict[str, Any]],
    clashes: Dict[str, float],
    prev_blind_jpg: Optional[Path] = None,
    swap_ab: bool = False,
) -> Dict[str, Any]:
    out_dir = foundry_suite_root() / "04_AutoLab_Builds" / folder_name / f"{kit_id}_{cycle_tag}"
    out_dir.mkdir(parents=True, exist_ok=True)

    stls: Dict[str, str] = {}
    auds: Dict[str, Dict[str, Any]] = {}
    total_pla = 0.0
    ovs: List[float] = []
    tris: List[int] = []
    failures: List[str] = []

    for pname, m_part in parts_bed.items():
        sp = out_dir / f"{kit_id}_{cycle_tag}_{pname}.stl"
        export_watertight_stl(m_part, sp, keep_largest_island=True)
        stls[pname] = str(sp)
        a = audit_terrain_stl(sp, part_specs[pname])
        auds[pname] = a
        total_pla += float(a["est_terrain_pla_g"])
        ovs.append(float(a["overhang_pct_gt52"]))
        tris.append(int(a["qa"]["triangles"]))
        failures.extend(a.get("failures", []))

    stl_asm = out_dir / f"{kit_id}_{cycle_tag}_Assembled_Showcase.stl"
    asm_m = batch_union(assembled_parts)
    export_watertight_stl(asm_m, stl_asm, keep_largest_island=False)
    stls["assembled"] = str(stl_asm)
    aud_asm = audit_terrain_stl(stl_asm, assembled_spec)

    balc_mm = aud_asm["balcony_fit"]["max_inscribed_base_mm"] if aud_asm.get("balcony_fit") else 0.0
    ov_str = "/".join(f"{v:.2f}" for v in ovs)
    clash_max = max(clashes.values()) if clashes else 0.0
    banner = (
        f"{kit_id} {cycle_tag.upper()} | "
        + (f"Deck={balc_mm:.1f}mm @3in | " if balc_mm > 0 else "")
        + f"ov52={ov_str}% | {total_pla:.0f}g | clash={clash_max:.3f}"
    )

    renders = render_macro_section_suite(
        stl_asm, out_dir, f"{kit_id}_{cycle_tag}",
        banner=banner, macro_shots=macro_shots, context_shots=context_shots,
    )
    ab_info = None
    if prev_blind_jpg and prev_blind_jpg.is_file():
        ab_jpg = out_dir / f"{kit_id}_{cycle_tag}_BLIND_AB.jpg"
        ab_info = compose_blind_macro_ab(prev_blind_jpg, renders["macro_blind"], ab_jpg, swap=swap_ab)

    summary = scrub_audit_dict({
        "id": kit_id,
        "cycle": cycle_tag,
        "pass": bool(all(a["terrain_pass"] for a in auds.values()) and aud_asm["terrain_pass"] and clash_max <= 0.001),
        "total_pla_g": round(total_pla, 1),
        "balcony_max_base_mm": round(balc_mm, 1),
        "ov52": ovs,
        "tris": tris,
        "clashes": clashes,
        "parts": auds,
        "stls": stls,
        "renders": {k: str(v) for k, v in renders.items()},
        "blind_ab": ab_info,
    })
    (out_dir / f"{kit_id}_{cycle_tag}_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps({
        "id": kit_id,
        "cycle": cycle_tag,
        "pass": summary["pass"],
        "ov52": ovs,
        "tris": tris,
        "balcony_mm": round(balc_mm, 1),
        "pla_g": round(total_pla, 1),
        "clashes": clashes,
        "failures": failures + aud_asm.get("failures", []),
        "renders": summary["renders"],
        "blind_ab": ab_info,
    }, indent=2))
    return summary
