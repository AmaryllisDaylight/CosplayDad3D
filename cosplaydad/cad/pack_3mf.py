#!/usr/bin/env python3
"""
Unified Native Bambu Studio Multi-Plate `.3mf` Packager (`cosplaydad.cad.pack_3mf`)
===================================================================================
Replaces one-off `pack_*_3mfs.py` scripts with a single reusable API and JSON
manifest CLI backed by `@CosplayDad3D`'s proven native Bambu P2S engine
(`build_mw100_bambu_3mf.build_native_multiplate_3mf`) and mandatory 3D build-plate
audit (`cosplaydad.cad.plate_audit`).

Manifest JSON schema:
{
  "title": "V8 Bracer Masters (P2S)",
  "output": "G:/My Drive/!cosplaydad3d/04_MakerWorld_Models/.../kit.3mf",
  "filaments": ["#8A734D"],
  "also_copy_to": ["optional/secondary/copy.3mf"],
  "audit": true,
  "plates": [
    {
      "name": "Plate 1 - Flagship Duo",
      "color": "#8A734D",
      "filament_idx": 1,
      "preset": "armor_tree_brim",
      "objects": [
        {"stl": "path/to/a.stl", "name": "Part_A", "x": 80.0, "y": 80.0},
        {"stl": "path/to/b.stl", "name": "Part_B", "x": 176.0, "y": 176.0}
      ]
    }
  ]
}
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import cosplaydad  # noqa: F401
from cosplaydad.cad import bambu_thumbnails, plate_audit
from cosplaydad.config import find_workspace_root

# Quality profiles for Bambu Studio P2S (`pack_3mf` defaults to `standard_020` for large multi-plate props!)
QUALITY_PROFILES: Dict[str, Dict[str, str]] = {
    "standard_020": {
        "print_settings_id": "0.20mm Standard @BBL P2S",
        "layer_height": "0.2",
        "initial_layer_print_height": "0.2",
        "top_shell_layers": "4",
        "bottom_shell_layers": "3",
        "wall_loops": "3",
        "sparse_infill_density": "15%",
        "sparse_infill_pattern": "gyroid",
        # Easy-peel single-wall slim tree supports (User permanent standard for 0.20mm layers!)
        "support_style": "tree_slim",
        "tree_support_wall_count": "1",
        "support_threshold_angle": "42",
        "support_top_z_distance": "0.3",
        "support_bottom_z_distance": "0.3",
        "support_object_xy_distance": "0.7",
        "support_interface_top_layers": "2",
        "support_interface_bottom_layers": "2",
    },
    "fine_016": {
        "print_settings_id": "0.16mm High Quality @BBL P2S",
        "layer_height": "0.16",
        "initial_layer_print_height": "0.2",
        "top_shell_layers": "5",
        "bottom_shell_layers": "4",
    },
    "high_012": {
        "print_settings_id": "0.12mm High Quality @BBL P2S",
        "layer_height": "0.12",
        "initial_layer_print_height": "0.2",
        "top_shell_layers": "6",
        "bottom_shell_layers": "4",
    },
}

# Reusable Bambu Studio object-override presets
PLATE_PRESETS: Dict[str, Dict[str, str]] = {
    "zero_support": {
        "brim_type": "no_brim",
        "enable_support": "0",
    },
    "brim_only": {
        "brim_type": "outer_only",
        "brim_width": "8",
        "enable_support": "0",
    },
    "armor_tree_brim": {
        "brim_type": "outer_only",
        "brim_width": "8",
        "enable_support": "1",
        "support_type": "tree(auto)",
        "support_on_build_plate_only": "1",
    },
    "prop_shell_light": {
        "brim_type": "outer_only",
        "brim_width": "8",
        "enable_support": "1",
        "support_type": "tree(auto)",
        "support_on_build_plate_only": "1",
        "wall_loops": "3",
        "sparse_infill_density": "10%",
    },
    "prop_shell_brim": {
        "brim_type": "outer_only",
        "brim_width": "8",
        "enable_support": "0",
        "wall_loops": "3",
        "sparse_infill_density": "10%",
    },
    "prop_spine_strong": {
        "brim_type": "outer_only",
        "brim_width": "8",
        "enable_support": "0",
        "wall_loops": "4",
        "sparse_infill_density": "15%",
    },
    "prop_spine_tree": {
        "brim_type": "outer_only",
        "brim_width": "8",
        "enable_support": "1",
        "support_type": "tree(auto)",
        "support_on_build_plate_only": "1",
        "wall_loops": "4",
        "sparse_infill_density": "15%",
    },
    "connector_solid": {
        "brim_type": "no_brim",
        "enable_support": "0",
        "wall_loops": "5",
        "sparse_infill_density": "100%",
        "sparse_infill_pattern": "rectilinear",
    },
    "petg_diffuser": {
        "brim_type": "outer_only",
        "brim_width": "5",
        "enable_support": "0",
        "wall_loops": "4",
        "sparse_infill_density": "0%",
    },
    "petg_diffuser_nobrim": {
        "brim_type": "no_brim",
        "enable_support": "0",
        "wall_loops": "4",
        "sparse_infill_density": "0%",
    },
    # Grimdark Tabletop Terrain presets (0.20mm / 0.16mm support-free, low-filament PLA!)
    "terrain_standard": {
        "brim_type": "no_brim",
        "enable_support": "0",
        "wall_loops": "2",
        "sparse_infill_density": "8%",
        "sparse_infill_pattern": "lightning",
    },
    "terrain_brim": {
        "brim_type": "outer_only",
        "brim_width": "5",
        "enable_support": "0",
        "wall_loops": "2",
        "sparse_infill_density": "8%",
        "sparse_infill_pattern": "gyroid",
    },
    "terrain_fuzzy_concrete": {
        "brim_type": "no_brim",
        "enable_support": "0",
        "wall_loops": "3",
        "sparse_infill_density": "8%",
        "sparse_infill_pattern": "lightning",
        "fuzzy_skin": "outside",
        "fuzzy_skin_point_distance": "0.25",
        "fuzzy_skin_thickness": "0.15",
    },
    "terrain_scatter_fine": {
        "brim_type": "no_brim",
        "enable_support": "0",
        "wall_loops": "3",
        "sparse_infill_density": "12%",
        "sparse_infill_pattern": "gyroid",
    },
    # Foldable / articulated PIP terrain hardened for Bambu PLA Tough+ (245 C)
    "terrain_foldable_tough": {
        "brim_type": "no_brim",
        "enable_support": "0",
        "wall_loops": "3",
        "sparse_infill_density": "10%",
        "sparse_infill_pattern": "gyroid",
    },
}


def _load_bambu_builder():
    """Import canonical `build_mw100_bambu_3mf` multi-plate engine cleanly."""
    fr_dir = find_workspace_root() / "scripts" / "franchises"
    if str(fr_dir) not in sys.path:
        sys.path.insert(0, str(fr_dir))
    import build_mw100_bambu_3mf as bm  # type: ignore

    return bm


def pack_plates(
    plates: Sequence[Tuple[str, str, int, List[Tuple[Path, str, float, float, Dict[str, str], int, str]]]],
    filaments: Sequence[str],
    out_path: Path,
    title: str,
    also_copy_to: Sequence[Path] = (),
    run_audit: bool = False,
    project_overrides: Optional[Dict[str, Any]] = None,
    quality: str = "standard_020",
) -> Path:
    """
    Build a verified native Bambu Studio multi-plate `.3mf` archive.
    Each physical STL becomes its own separate clickable `<object>` (`islands == 1`).
    Defaults to `standard_020` (`0.20mm Standard @BBL P2S`) for stronger Z-layer adhesion
    and faster print times on multi-plate cosplay props; pass `quality="high_012"` for
    tiny jewelry/miniatures.
    """
    if quality not in QUALITY_PROFILES:
        raise ValueError(f"Unknown quality profile {quality!r}; choose from {sorted(QUALITY_PROFILES)}")
    merged_overrides: Dict[str, Any] = dict(QUALITY_PROFILES[quality])
    if project_overrides:
        merged_overrides.update(project_overrides)

    # Studio Rule (prop-qa-gate): NEVER lock per-object `"enable_support": "0"` when the
    # whole kit is support-free (global `project_overrides["enable_support"] = "0"` only),
    # so makers can still toggle supports globally in Bambu Studio if desired!
    any_obj_needs_support = any(
        str(obj_ov.get("enable_support", "0")) == "1"
        for _, _, _, objs in plates
        for _, _, _, _, obj_ov, _, _ in objs
    )
    global_sup_enabled = str(merged_overrides.get("enable_support", "0")) == "1"
    if not any_obj_needs_support and not global_sup_enabled:
        merged_overrides.setdefault("enable_support", "0")
        sanitized_plates = []
        for p_name, p_col, p_fil, objs in plates:
            clean_objs = []
            for stl_p, lbl, cx, cy, obj_ov, ext_slot, col_hex in objs:
                ov_copy = {k: v for k, v in obj_ov.items() if not (k == "enable_support" and str(v) == "0")}
                clean_objs.append((stl_p, lbl, cx, cy, ov_copy, ext_slot, col_hex))
            sanitized_plates.append((p_name, p_col, p_fil, clean_objs))
        plates_to_pack = sanitized_plates
    else:
        plates_to_pack = list(plates)

    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    bm = _load_bambu_builder()
    bm.build_native_multiplate_3mf(
        plates_to_pack,
        list(filaments),
        out_path,
        title,
        project_overrides=merged_overrides,
    )

    for extra in also_copy_to:
        extra_p = Path(extra)
        extra_p.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(out_path, extra_p)

    if run_audit:
        audit_res = plate_audit.audit_3mf(out_path)
        if isinstance(audit_res, dict) and audit_res.get("failures"):
            raise RuntimeError(
                f"3MF build-plate audit failed for {out_path.name}: {audit_res['failures']}"
            )
        if isinstance(audit_res, int) and audit_res != 0:
            raise RuntimeError(f"3MF build-plate audit failed for {out_path.name} (code={audit_res})")
    return out_path


def pack_from_manifest(manifest_path: Path, run_audit_override: Optional[bool] = None) -> Path:
    """Build a native multi-plate `.3mf` from a JSON manifest file."""
    manifest_path = Path(manifest_path).resolve()
    base_dir = manifest_path.parent
    data: Dict[str, Any] = json.loads(manifest_path.read_text(encoding="utf-8"))

    filaments = list(data.get("filaments") or ["#8A734D"])
    title = str(data.get("title") or manifest_path.stem)
    out_raw = Path(data["output"])
    out_path = out_raw if out_raw.is_absolute() else (base_dir / out_raw)

    plates_spec = []
    for p in data["plates"]:
        plate_name = str(p["name"])
        plate_color = str(p.get("color") or filaments[0])
        plate_fil = int(p.get("filament_idx", 1))
        preset_ov = dict(PLATE_PRESETS.get(str(p.get("preset", "")), {}))
        preset_ov.update({str(k): str(v) for k, v in (p.get("overrides") or {}).items()})

        objs = []
        for obj in p["objects"]:
            stl_raw = Path(obj["stl"])
            stl_path = stl_raw if stl_raw.is_absolute() else (base_dir / stl_raw)
            if not stl_path.exists():
                raise FileNotFoundError(f"STL not found in manifest: {stl_path}")
            obj_ov = dict(preset_ov)
            obj_ov.update({str(k): str(v) for k, v in (obj.get("overrides") or {}).items()})
            objs.append(
                (
                    stl_path,
                    str(obj.get("name") or stl_path.stem),
                    float(obj.get("x", 128.0)),
                    float(obj.get("y", 128.0)),
                    obj_ov,
                    int(obj.get("filament_idx", plate_fil)),
                    str(obj.get("color") or plate_color),
                )
            )
        plates_spec.append((plate_name, plate_color, plate_fil, objs))

    copies = [
        (Path(c) if Path(c).is_absolute() else (base_dir / c))
        for c in data.get("also_copy_to", [])
    ]
    do_audit = bool(data.get("audit", False)) if run_audit_override is None else run_audit_override
    return pack_plates(
        plates_spec,
        filaments=filaments,
        out_path=out_path,
        title=title,
        also_copy_to=copies,
        run_audit=do_audit,
        project_overrides=data.get("project_overrides"),
        quality=str(data.get("quality", "standard_020")),
    )


def pack_single_plate_stls(
    stl_paths: Sequence[Path],
    out_path: Path,
    title: str = "",
    preset: str = "zero_support",
    color: str = "#8A734D",
    run_audit: bool = False,
    quality: str = "standard_020",
) -> Path:
    """Quick helper: pack 1–4 STLs onto a single `256x256 mm` Bambu P2S plate."""
    stls = [Path(s).resolve() for s in stl_paths]
    if not stls:
        raise ValueError("Provide at least one STL file to pack.")
    coords_map = {
        1: [(128.0, 128.0)],
        2: [(78.0, 128.0), (178.0, 128.0)],
        3: [(78.0, 82.0), (178.0, 82.0), (128.0, 178.0)],
        4: [(76.0, 76.0), (180.0, 76.0), (76.0, 180.0), (180.0, 180.0)],
    }
    coords = coords_map.get(len(stls)) or [(128.0, 128.0) for _ in stls]
    ov = dict(PLATE_PRESETS.get(preset, PLATE_PRESETS["zero_support"]))
    objs = [
        (stl, stl.stem, cx, cy, ov, 1, color)
        for stl, (cx, cy) in zip(stls, coords)
    ]
    plate_title = title or out_path.stem
    return pack_plates(
        [(f"Plate 1 - {plate_title}", color, 1, objs)],
        filaments=[color],
        out_path=Path(out_path),
        title=plate_title,
        run_audit=run_audit,
        quality=quality,
    )


def inject_thumbnails(target_3mf: Path, *args, **kwargs):
    """Re-export thumbnail injector helper from `cosplaydad.cad.bambu_thumbnails`."""
    return bambu_thumbnails.inject_plate_thumbs_into_3mf(target_3mf, *args, **kwargs)


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(
        description="Unified @CosplayDad3D Bambu Studio multi-plate .3mf packager"
    )
    ap.add_argument(
        "inputs",
        nargs="+",
        help="Either a single .json manifest OR one or more .stl files to pack on 1 plate",
    )
    ap.add_argument("-o", "--output", help="Output .3mf path (required when passing raw .stl files)")
    ap.add_argument("--title", default="", help="Project title metadata inside the .3mf")
    ap.add_argument(
        "--preset",
        choices=sorted(PLATE_PRESETS.keys()),
        default="zero_support",
        help="Print override preset for quick STL packing",
    )
    ap.add_argument("--color", default="#8A734D", help="Filament hex color")
    ap.add_argument(
        "--quality",
        choices=sorted(QUALITY_PROFILES.keys()),
        default="standard_020",
        help="Bambu quality profile (default: standard_020 = 0.20mm Standard)",
    )
    ap.add_argument("--audit", action="store_true", help="Run 3D plate orientation audit after packing")
    args = ap.parse_args(argv)

    paths = [Path(p) for p in args.inputs]
    if len(paths) == 1 and paths[0].suffix.lower() == ".json":
        out = pack_from_manifest(paths[0], run_audit_override=True if args.audit else None)
    else:
        if not args.output:
            ap.error("--output is required when packing raw .stl files.")
        out = pack_single_plate_stls(
            paths,
            Path(args.output),
            title=args.title,
            preset=args.preset,
            color=args.color,
            run_audit=args.audit,
            quality=args.quality,
        )
    print(f"[pack_3mf] Packed verified native Bambu .3mf -> {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
