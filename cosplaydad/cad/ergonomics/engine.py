#!/usr/bin/env python3
"""
CosplayDad3D Wearable Ergonomics Engine v2 (`wearable_ergo_v2.py`)
====================================================================
Unified autonomous engine for cosplay mask, helmet, and articulated armor ergonomics:
  1. `mask_ergonomics`: Multi-zone anatomical fit auditor (`S`/`M`/`L`/`XL`),
     eyeglasses frame keep-out clearance verifier, binocular/peripheral/downward
     Sightline FOV raycaster, and Uniform Shell & Comfort-Rim Refitter.
  2. `articulated_lame_forge`: Parametric multi-lame articulated shoulder pauldron &
     elbow/knee cop generator with full `0° → 110°` kinematic flexion collision audit.
  3. `universal_fit_ring`: Universal 5.0 mm tall flat-bottomed anthropometric Fit-Test
     Ring extractor (any mask/helmet/bracer/pauldron STL) with embossed size tag and
     real Bambu Studio CLI slicer verification (`< 12 min`, `< 10 g`, `0` warnings).
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, Dict, Optional, Sequence

try:
    from .articulated_lame_forge import (
        audit_articulated_flexion,
        build_articulated_elbow_cop,
        build_articulated_pauldron,
        pose_articulated_assembly,
    )
    from .mask_ergonomics import (
        HEAD_CENTER,
        HEAD_SIZE_SPECS,
        audit_mask_fit,
        audit_mask_multiscale,
        audit_wall_uniformity,
        build_eyeglasses_keepout_manifold,
        compute_sightline_fov,
        decimate_raw_mesh_cached,
        load_head_mannequin_scaled,
        refit_raw_mask_ergonomic,
        seat_mask_on_head,
    )
    from .universal_fit_ring import (
        extract_fit_ring_from_stl,
        slice_and_audit_fit_ring,
    )
except ImportError:
    from articulated_lame_forge import (  # type: ignore
        audit_articulated_flexion,
        build_articulated_elbow_cop,
        build_articulated_pauldron,
        pose_articulated_assembly,
    )
    from mask_ergonomics import (  # type: ignore
        HEAD_CENTER,
        HEAD_SIZE_SPECS,
        audit_mask_fit,
        audit_mask_multiscale,
        audit_wall_uniformity,
        build_eyeglasses_keepout_manifold,
        compute_sightline_fov,
        decimate_raw_mesh_cached,
        load_head_mannequin_scaled,
        refit_raw_mask_ergonomic,
        seat_mask_on_head,
    )
    from universal_fit_ring import (  # type: ignore
        extract_fit_ring_from_stl,
        slice_and_audit_fit_ring,
    )


class WearableErgoEngine:
    """High-level orchestration API for auditing, refitting, articulating, and fit-ringing wearables."""

    def __init__(self, work_dir: Path) -> None:
        self.work_dir = Path(work_dir)
        self.work_dir.mkdir(parents=True, exist_ok=True)

    def audit_mask(
        self,
        mask_stl: Path,
        sizes: Sequence[str] = ("S", "M", "L", "XL"),
        auto_seat: bool = True,
    ) -> Dict[str, Any]:
        """Run full multi-scale (`S`/`M`/`L`/`XL`) ergonomic, glasses, FOV & wall audit on a mask STL."""
        primary = audit_mask_fit(mask_stl, size="M", auto_seat=auto_seat, include_fov=True, include_wall_audit=True)
        multiscale = audit_mask_multiscale(mask_stl, sizes=sizes, auto_seat=auto_seat)
        clean_primary = {k: v for k, v in primary.items() if k != "seated_mesh"}
        return {"primary_M": clean_primary, "multiscale": multiscale}

    def refit_mask(
        self,
        raw_stl: Path,
        out_stl: Path,
        *,
        target_size: str = "M",
        target_wall_mm: float = 3.4,
        eyeglasses_compatible: bool = True,
        add_comfort_rim: bool = True,
        add_strap_bridges: bool = True,
        eye_w_mm: float = 45.0,
        eye_h_mm: float = 28.0,
        eye_inner_flare: float = 1.24,
        cache_decimated_path: Optional[Path] = None,
    ) -> Dict[str, Any]:
        """Refit a raw solid mask sculpt into a uniform watertight ergonomic mask + extract its 5 mm Fit-Test Ring."""
        res = refit_raw_mask_ergonomic(
            raw_stl=raw_stl,
            out_stl=out_stl,
            target_size=target_size,
            target_wall_mm=target_wall_mm,
            eyeglasses_compatible=eyeglasses_compatible,
            add_comfort_rim=add_comfort_rim,
            add_strap_bridges=add_strap_bridges,
            eye_w_mm=eye_w_mm,
            eye_h_mm=eye_h_mm,
            eye_inner_flare=eye_inner_flare,
            cache_decimated_path=cache_decimated_path,
        )
        return {k: v for k, v in res.items() if k != "seated_mesh"}

    def build_and_audit_articulated_suite(
        self,
        out_dir: Optional[Path] = None,
        angles_deg: Sequence[float] = (0.0, 25.0, 50.0, 75.0, 95.0, 110.0),
    ) -> Dict[str, Any]:
        """Generate & sweep both the 5-lame Elbow/Knee Cop and 4-lame Shoulder Pauldron across `0° → 110°`."""
        target_dir = Path(out_dir) if out_dir is not None else (self.work_dir / "articulated")
        elbow = build_articulated_elbow_cop()
        pauldron = build_articulated_pauldron()
        elbow_audit = audit_articulated_flexion(elbow, angles_deg=angles_deg, out_dir=target_dir / "elbow_cop")
        pauldron_audit = audit_articulated_flexion(pauldron, angles_deg=angles_deg, out_dir=target_dir / "pauldron")
        return {
            "elbow_cop": elbow_audit,
            "shoulder_pauldron": pauldron_audit,
            "all_pass": bool(elbow_audit["flexion_pass"] and pauldron_audit["flexion_pass"]),
        }

    def generate_and_slice_fit_ring(
        self,
        wearable_stl: Path,
        out_stl: Path,
        *,
        mode: str = "auto",
        size_tag: str = "M",
        out_3mf: Optional[Path] = None,
        run_slicer: bool = True,
    ) -> Dict[str, Any]:
        """Extract a 5.0 mm Fit-Test Ring from ANY wearable STL and optionally slice in real Bambu Studio CLI."""
        ring_meta = extract_fit_ring_from_stl(
            wearable_stl=wearable_stl,
            out_stl=out_stl,
            mode=mode,
            size_tag=size_tag,
        )
        if run_slicer:
            ring_meta["bambu_slice"] = slice_and_audit_fit_ring(out_stl, out_3mf=out_3mf)
        return ring_meta


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="CosplayDad3D Wearable Ergonomics Engine v2")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_aud = sub.add_parser("audit-mask")
    p_aud.add_argument("stl", type=Path)
    p_aud.add_argument("--size", default="M")

    p_ref = sub.add_parser("refit-mask")
    p_ref.add_argument("raw_stl", type=Path)
    p_ref.add_argument("out_stl", type=Path)
    p_ref.add_argument("--size", default="M")
    p_ref.add_argument("--wall", type=float, default=3.4)

    p_ring = sub.add_parser("fit-ring")
    p_ring.add_argument("stl", type=Path)
    p_ring.add_argument("out_stl", type=Path)
    p_ring.add_argument("--mode", default="auto")
    p_ring.add_argument("--tag", default="M")
    p_ring.add_argument("--no-slice", action="store_true")

    args = ap.parse_args(argv)
    eng = WearableErgoEngine(Path("."))
    if args.cmd == "audit-mask":
        res = audit_mask_fit(args.stl, size=args.size)
        res.pop("seated_mesh", None)
    elif args.cmd == "refit-mask":
        res = eng.refit_mask(args.raw_stl, args.out_stl, target_size=args.size, target_wall_mm=args.wall)
    else:
        res = eng.generate_and_slice_fit_ring(
            args.stl, args.out_stl, mode=args.mode, size_tag=args.tag, run_slicer=not args.no_slice
        )
    print(json.dumps(res, indent=2))
    return 0


__all__ = [
    "WearableErgoEngine",
    "HEAD_CENTER",
    "HEAD_SIZE_SPECS",
    "audit_mask_fit",
    "audit_mask_multiscale",
    "audit_wall_uniformity",
    "build_eyeglasses_keepout_manifold",
    "compute_sightline_fov",
    "decimate_raw_mesh_cached",
    "load_head_mannequin_scaled",
    "refit_raw_mask_ergonomic",
    "seat_mask_on_head",
    "build_articulated_elbow_cop",
    "build_articulated_pauldron",
    "pose_articulated_assembly",
    "audit_articulated_flexion",
    "extract_fit_ring_from_stl",
    "slice_and_audit_fit_ring",
]

if __name__ == "__main__":
    raise SystemExit(main())
