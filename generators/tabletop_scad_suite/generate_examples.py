#!/usr/bin/env python3
"""
MakerWorld Example STL Exporter, 3MF Starter-Plate Builder & 2x2 Showcase Collage Generator
Supports:
  --stl-only      Export all 19 example STLs via OpenSCAD CLI
  --collage-only  Rebuild 2x2 00_showcase_grid.png collages from existing 1600x1200 PNG renders
  --build-3mf     Build 4 ready-to-print & MakerWorld-uploadable .3mf plates via Bambu Studio CLI
"""

import argparse
import glob
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

SUITE_DIR = Path(__file__).resolve().parent
EXAMPLES_DIR = SUITE_DIR / "examples"
PROFILES_3MF_DIR = SUITE_DIR / "print_profiles"

IMG_WIDTH = 1600
IMG_HEIGHT = 1200
COLOR_SCHEME = "Tomorrow"

CAM_TOP = "0,0,0,55,0,35,0"
CAM_BOTTOM = "0,0,0,125,0,35,0"


# ---------------------------------------------------------------------------
# Exact Example Configurations (All 19 Export STLs for Headless Blender)
# ---------------------------------------------------------------------------
SUITES = [
    {
        "scad_file": "01_universal_miniature_bases.scad",
        "out_folder": "01_universal_miniature_bases",
        "collage_indices": [0, 1, 2, 3],
        "items": [
            {
                "stem": "01_round_32mm_beveled_batch",
                "label": "32mm Beveled Squad Batch (5x2)",
                "export_stl": True,
                "camera": CAM_TOP,
                "params": {
                    "base_shape": "round",
                    "round_preset": "32",
                    "rim_style": "beveled",
                    "batch_rows": 2,
                    "batch_cols": 5,
                },
            },
            {
                "stem": "02_round_40mm_lipped_arcs",
                "label": "40mm Lipped Dish + 90-deg Firing Arcs",
                "export_stl": True,
                "camera": CAM_TOP,
                "params": {
                    "base_shape": "round",
                    "round_preset": "40",
                    "rim_style": "lipped",
                    "firing_arcs": "arc_90",
                },
            },
            {
                "stem": "03_underside_magnet_penny",
                "label": "Underside: Dual Magnets + Penny Weight",
                "export_stl": True,
                "camera": CAM_BOTTOM,
                "params": {
                    "base_shape": "round",
                    "round_preset": "50",
                    "hollow_underside": True,
                    "magnet_pocket": "5x2",
                    "weight_recess": "penny",
                },
            },
            {
                "stem": "04_oval_90x52_dual_slot",
                "label": "90x52mm Cavalry Oval + Dual Tab Slots",
                "export_stl": True,
                "camera": CAM_TOP,
                "params": {
                    "base_shape": "oval",
                    "oval_preset": "90x52",
                    "tab_slot_style": "dual",
                },
            },
            {
                "stem": "05_hex_31_75mm_beveled",
                "label": "31.75mm Beveled Hex Base",
                "export_stl": True,
                "camera": CAM_TOP,
                "params": {
                    "base_shape": "hex",
                    "hex_preset": "31.75",
                    "firing_arcs": "none",
                },
            },
        ],
    },
    {
        "scad_file": "02_parametric_movement_trays.scad",
        "out_folder": "02_parametric_movement_trays",
        "collage_indices": [0, 1, 2, 4],
        "items": [
            {
                "stem": "01_round_32mm_grid_5x2",
                "label": "32mm Round Formation Grid (5x2)",
                "export_stl": True,
                "camera": CAM_TOP,
                "params": {
                    "slot_shape": "round",
                    "size_preset": "r32",
                    "layout_mode": "grid",
                    "tray_rows": 2,
                    "tray_cols": 5,
                },
            },
            {
                "stem": "02_round_32mm_staggered_contoured",
                "label": "Staggered Honeycomb + Finger Cutouts",
                "export_stl": True,
                "camera": CAM_TOP,
                "params": {
                    "slot_shape": "round",
                    "size_preset": "r32",
                    "layout_mode": "staggered",
                    "outer_contour_style": "contoured",
                    "rim_style": "finger_cutouts",
                    "tray_rows": 2,
                    "tray_cols": 5,
                },
            },
            {
                "stem": "03_square_25mm_open_back_bay",
                "label": "25mm Rank-and-File Slide-In U-Tray",
                "export_stl": True,
                "camera": CAM_TOP,
                "params": {
                    "slot_shape": "square",
                    "size_preset": "r25",
                    "layout_mode": "grid",
                    "inner_divider_gap": 0.0,
                    "rim_style": "open_back",
                    "tray_rows": 2,
                    "tray_cols": 5,
                },
            },
            {
                "stem": "04_square_20mm_spaced_coherency",
                "label": "20mm Spaced to 25mm Footprint Tray",
                "export_stl": True,
                "camera": CAM_TOP,
                "params": {
                    "slot_shape": "square",
                    "size_preset": "r20",
                    "layout_mode": "spaced",
                    "coherency_gap": 5.0,
                    "tray_rows": 2,
                    "tray_cols": 5,
                },
            },
            {
                "stem": "05_underside_slot_corner_magnets",
                "label": "Underside: Slot + Corner Case Magnets",
                "export_stl": True,
                "camera": CAM_BOTTOM,
                "params": {
                    "slot_shape": "round",
                    "size_preset": "r32",
                    "layout_mode": "grid",
                    "tray_rows": 2,
                    "tray_cols": 5,
                    "slot_magnets": True,
                    "corner_magnets": True,
                },
            },
        ],
    },
    {
        "scad_file": "03_base_size_converters.scad",
        "out_folder": "03_base_size_converters",
        "collage_indices": [0, 1, 2, 3],
        "items": [
            {
                "stem": "01_round_25_to_32_open_ring",
                "label": "25mm to 32mm Open Rings (3x2 Squad)",
                "export_stl": True,
                "camera": CAM_TOP,
                "params": {
                    "conversion_mode": "round_to_round",
                    "upgrade_preset": "u_25_32",
                    "converter_style": "open_ring",
                    "batch_rows": 2,
                    "batch_cols": 3,
                },
            },
            {
                "stem": "02_square_20_to_25_cradle_magnet",
                "label": "20mm to 25mm Square Cradle + Magnet",
                "export_stl": True,
                "camera": CAM_TOP,
                "params": {
                    "conversion_mode": "square_to_square",
                    "upgrade_preset": "u_20_25",
                    "converter_style": "cradle",
                    "cradle_magnet": "5x2",
                },
            },
            {
                "stem": "03_round_to_square_adapter",
                "label": "25mm Round to 30mm Square Adapter",
                "export_stl": True,
                "camera": CAM_TOP,
                "params": {
                    "conversion_mode": "round_to_square",
                    "old_base_size": 25.0,
                    "new_base_size": 30.0,
                    "converter_style": "cradle",
                },
            },
            {
                "stem": "04_open_ring_flex_slit",
                "label": "32mm to 40mm Clip-On Flex Slit Ring",
                "export_stl": True,
                "camera": CAM_TOP,
                "params": {
                    "conversion_mode": "round_to_round",
                    "upgrade_preset": "u_32_40",
                    "converter_style": "open_ring",
                    "open_ring_flex_slit": True,
                },
            },
        ],
    },
    {
        "scad_file": "04_display_plinths_and_flight_stands.scad",
        "out_folder": "04_display_plinths_and_flight_stands",
        "collage_indices": [0, 1, 3, 4],
        "items": [
            {
                "stem": "01_plinth_octagon_stepped_integrated",
                "label": "Stepped Octagon Plinth + Nameplate",
                "export_stl": True,
                "camera": CAM_TOP,
                "params": {
                    "mode": "plinth",
                    "plinth_shape": "octagon",
                    "plinth_profile": "stepped",
                    "nameplate_mount": "integrated",
                    "nameplate_text": "CHAMPION",
                },
            },
            {
                "stem": "02_plinth_round_cove_separate_plate",
                "label": "Concave Cove Plinth + 1-Swap Plate",
                "export_stl": True,
                "camera": CAM_TOP,
                "params": {
                    "mode": "plinth",
                    "plinth_shape": "round",
                    "plinth_profile": "cove",
                    "nameplate_mount": "separate_plate",
                    "nameplate_text": "VANGUARD",
                },
            },
            {
                "stem": "03_plinth_underside_vaulted_core",
                "label": "Underside: Support-Free Vaulted Core",
                "export_stl": True,
                "camera": CAM_BOTTOM,
                "params": {
                    "mode": "plinth",
                    "plinth_shape": "octagon",
                    "plinth_profile": "stepped",
                    "hollow_plinth_core": True,
                },
            },
            {
                "stem": "04_flight_60mm_curved_magnet_stem",
                "label": "60mm Flight Base + Flat-Print Stem",
                "export_stl": True,
                "camera": CAM_TOP,
                "params": {
                    "mode": "flight",
                    "flight_base_preset": "r60",
                    "include_printable_stem": True,
                    "stem_style": "curved",
                    "stem_top_mount": "magnet_pad",
                },
            },
            {
                "stem": "05_flight_90x52_oval_underside_weight",
                "label": "90x52mm Oval Flight Base + Nickel Pocket",
                "export_stl": True,
                "camera": CAM_BOTTOM,
                "params": {
                    "mode": "flight",
                    "flight_base_preset": "ov90x52",
                    "include_printable_stem": False,
                    "flight_weight_recess": "nickel",
                },
            },
        ],
    },
]


def find_openscad_binary(explicit_path: str | None = None) -> str:
    """Locate openscad CLI binary across PATH and standard Windows install paths."""
    if explicit_path and Path(explicit_path).exists():
        return str(Path(explicit_path))

    env_bin = os.environ.get("OPENSCAD_BIN")
    if env_bin and Path(env_bin).exists():
        return str(Path(env_bin))

    for name in ("openscad.com", "openscad.exe", "openscad"):
        found = shutil.which(name)
        if found:
            return found

    search_patterns = [
        r"C:\Program Files\OpenSCAD*\openscad.com",
        r"C:\Program Files\OpenSCAD*\openscad.exe",
        r"C:\Program Files (x86)\OpenSCAD*\openscad.com",
        r"C:\Program Files (x86)\OpenSCAD*\openscad.exe",
        str(Path.home() / "AppData" / "Local" / "Programs" / "OpenSCAD*" / "openscad.com"),
        str(Path.home() / "AppData" / "Local" / "Programs" / "OpenSCAD*" / "openscad.exe"),
        str(SUITE_DIR / ".tools" / "OpenSCAD*" / "openscad.com"),
        str(SUITE_DIR / ".tools" / "OpenSCAD*" / "openscad.exe"),
    ]
    for pattern in search_patterns:
        matches = sorted(glob.glob(pattern), reverse=True)
        if matches:
            return matches[0]

    raise FileNotFoundError(
        "Could not locate OpenSCAD CLI binary (`openscad.com` / `openscad.exe`)."
    )


def find_bambu_studio_binary() -> str | None:
    """Locate Bambu Studio or OrcaSlicer executable for native .3mf plate packaging."""
    candidates = [
        r"C:\Program Files\Bambu Studio\bambu-studio.exe",
        r"C:\Program Files\OrcaSlicer\orca-slicer.exe",
        str(Path.home() / "AppData" / "Local" / "Programs" / "Bambu Studio" / "bambu-studio.exe"),
        str(Path.home() / "AppData" / "Local" / "Programs" / "OrcaSlicer" / "orca-slicer.exe"),
    ]
    for c in candidates:
        if os.path.exists(c):
            return c
    return shutil.which("bambu-studio") or shutil.which("orca-slicer")


def supports_manifold_backend(openscad_bin: str) -> bool:
    """Detect whether the installed OpenSCAD version supports --backend=Manifold."""
    try:
        res = subprocess.run(
            [openscad_bin, "--help"],
            capture_output=True,
            text=True,
            timeout=15,
        )
        help_text = (res.stdout or "") + (res.stderr or "")
        return "--backend" in help_text and "Manifold" in help_text
    except Exception:
        return False


def format_scad_define(key: str, val) -> str:
    """Format a Python value into an OpenSCAD -D key=value assignment."""
    if isinstance(val, bool):
        return f"{key}={'true' if val else 'false'}"
    if isinstance(val, str):
        escaped = val.replace("\\", "\\\\").replace('"', '\\"')
        return f'{key}="{escaped}"'
    return f"{key}={val}"


def run_openscad(
    openscad_bin: str,
    use_manifold: bool,
    scad_path: Path,
    out_path: Path,
    params: dict,
    camera: str | None = None,
) -> None:
    """Execute OpenSCAD CLI to produce a PNG render or STL mesh."""
    cmd = [openscad_bin]
    if use_manifold:
        cmd.append("--backend=Manifold")

    if out_path.suffix.lower() == ".png":
        cmd.extend([
            "--render",
            f"--imgsize={IMG_WIDTH},{IMG_HEIGHT}",
            f"--colorscheme={COLOR_SCHEME}",
            "--projection=p",
            "--autocenter",
            "--viewall",
        ])
        if camera:
            cmd.append(f"--camera={camera}")

    for k, v in params.items():
        cmd.extend(["-D", format_scad_define(k, v)])
    if "cli_preview" not in params:
        cmd.extend(["-D", "cli_preview=true"])

    cmd.extend(["-o", str(out_path), str(scad_path)])

    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0 or not out_path.exists() or out_path.stat().st_size == 0:
        err_msg = (res.stderr or res.stdout or "").strip()
        raise RuntimeError(
            f"OpenSCAD failed for {out_path.name} (code {res.returncode}):\n{err_msg}"
        )


def load_badge_font(size: int = 22) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    """Load a clean modern sans-serif UI font for collage badges."""
    candidates = [
        r"C:\Windows\Fonts\segoeuib.ttf",
        r"C:\Windows\Fonts\segoeui.ttf",
        r"C:\Windows\Fonts\arialbd.ttf",
        r"C:\Windows\Fonts\calibrib.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    ]
    for fp in candidates:
        if os.path.exists(fp):
            try:
                return ImageFont.truetype(fp, size=size)
            except Exception:
                continue
    return ImageFont.load_default()


def build_showcase_collage(
    tile_entries: list[tuple[Path, str]],
    out_collage_path: Path,
) -> None:
    """Compose 4 rendered 1600x1200 images into a crisp 1600x1200 2x2 showcase grid."""
    if len(tile_entries) != 4:
        raise ValueError("2x2 showcase collage requires exactly 4 tile entries.")

    divider = 6
    tile_w = (IMG_WIDTH - divider) // 2   # 797 px
    tile_h = (IMG_HEIGHT - divider) // 2  # 597 px

    canvas = Image.new("RGBA", (IMG_WIDTH, IMG_HEIGHT), (218, 222, 229, 255))
    font = load_badge_font(22)

    coords = [
        (0, 0),
        (tile_w + divider, 0),
        (0, tile_h + divider),
        (tile_w + divider, tile_h + divider),
    ]

    for (img_path, label_text), (tx, ty) in zip(tile_entries, coords):
        with Image.open(img_path) as src:
            tile = src.convert("RGBA").resize((tile_w, tile_h), Image.Resampling.LANCZOS)

        overlay = Image.new("RGBA", (tile_w, tile_h), (0, 0, 0, 0))
        draw = ImageDraw.Draw(overlay)

        bbox = draw.textbbox((0, 0), label_text, font=font)
        tw = bbox[2] - bbox[0]
        th = bbox[3] - bbox[1]

        pad_x = 16
        pad_y = 9
        margin_left = 18
        margin_bottom = 18

        pill_w = tw + pad_x * 2
        pill_h = th + pad_y * 2
        rx0 = margin_left
        ry0 = tile_h - margin_bottom - pill_h
        rx1 = rx0 + pill_w
        ry1 = ry0 + pill_h

        draw.rounded_rectangle(
            [rx0 + 2, ry0 + 3, rx1 + 2, ry1 + 3],
            radius=10,
            fill=(0, 0, 0, 65),
        )
        draw.rounded_rectangle(
            [rx0, ry0, rx1, ry1],
            radius=10,
            fill=(24, 30, 38, 230),
            outline=(255, 255, 255, 58),
            width=1,
        )
        draw.text(
            (rx0 + pad_x - bbox[0], ry0 + pad_y - bbox[1]),
            label_text,
            font=font,
            fill=(248, 250, 252, 255),
        )

        composited_tile = Image.alpha_composite(tile, overlay)
        canvas.paste(composited_tile, (tx, ty))

    canvas.convert("RGB").save(out_collage_path, format="PNG", optimize=True)


def build_makerworld_3mf_profiles(openscad_bin: str, use_manifold: bool) -> list[Path]:
    """Generate 4 ready-to-print & MakerWorld-uploadable Bambu Studio .3mf starter plates."""
    slicer_bin = find_bambu_studio_binary()
    PROFILES_3MF_DIR.mkdir(parents=True, exist_ok=True)
    generated: list[Path] = []

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)

        # 1. Universal Miniature Bases: fast 4-base sampler plate (32mm bevel, 40mm lipped+arcs, 50mm mag+penny, 31.75mm hex)
        scad_01 = SUITE_DIR / "01_universal_miniature_bases.scad"
        b1_32 = tmp / "32mm_beveled_round.stl"
        run_openscad(openscad_bin, use_manifold, scad_01, b1_32, {
            "base_shape": "round", "round_preset": "32", "rim_style": "beveled"
        })
        stls_01 = [
            b1_32,
            EXAMPLES_DIR / "01_universal_miniature_bases" / "stls" / "02_round_40mm_lipped_arcs.stl",
            EXAMPLES_DIR / "01_universal_miniature_bases" / "stls" / "03_underside_magnet_penny.stl",
            EXAMPLES_DIR / "01_universal_miniature_bases" / "stls" / "05_hex_31_75mm_beveled.stl",
        ]

        # 2. Parametric Movement Trays: 32mm 5x2 Staggered Honeycomb + Finger Cutouts tray
        stls_02 = [
            EXAMPLES_DIR / "02_parametric_movement_trays" / "stls" / "02_round_32mm_staggered_contoured.stl",
        ]

        # 3. Base Size Converters: fast 4-converter sampler plate (1 of each converter style)
        scad_03 = SUITE_DIR / "03_base_size_converters.scad"
        c1_ring = tmp / "25_to_32mm_open_ring.stl"
        run_openscad(openscad_bin, use_manifold, scad_03, c1_ring, {
            "conversion_mode": "round_to_round", "upgrade_preset": "u_25_32", "converter_style": "open_ring"
        })
        stls_03 = [
            c1_ring,
            EXAMPLES_DIR / "03_base_size_converters" / "stls" / "02_square_20_to_25_cradle_magnet.stl",
            EXAMPLES_DIR / "03_base_size_converters" / "stls" / "03_round_to_square_adapter.stl",
            EXAMPLES_DIR / "03_base_size_converters" / "stls" / "04_open_ring_flex_slit.stl",
        ]

        # 4. Display Plinths & Flight Stands: Stepped Octagon Plinth + 60mm Curved Flight Stand Set
        stls_04 = [
            EXAMPLES_DIR / "04_display_plinths_and_flight_stands" / "stls" / "01_plinth_octagon_stepped_integrated.stl",
            EXAMPLES_DIR / "04_display_plinths_and_flight_stands" / "stls" / "04_flight_60mm_curved_magnet_stem.stl",
        ]

        plate_jobs = [
            ("01_universal_miniature_bases_sampler.3mf", stls_01),
            ("02_parametric_movement_trays_5x2_staggered.3mf", stls_02),
            ("03_base_size_converters_sampler.3mf", stls_03),
            ("04_display_plinths_and_flight_stands_set.3mf", stls_04),
        ]

        for filename, part_stls in plate_jobs:
            out_3mf = PROFILES_3MF_DIR / filename
            if out_3mf.exists():
                out_3mf.unlink()

            if slicer_bin:
                raw_3mf = tmp / f"raw_{filename}"
                cmd = [
                    slicer_bin,
                    "--arrange", "1",
                    "--export-3mf", str(raw_3mf),
                    *[str(p) for p in part_stls],
                ]
                subprocess.run(cmd, capture_output=True, text=True, check=True)
                # Strip uninitialized CLI printer/filament preset configs so Bambu Studio opens
                # the arranged geometry cleanly using the user's active printer with zero G-code popup
                skip_entries = {
                    "Metadata/project_settings.config",
                    "Metadata/slice_info.config",
                    "Metadata/filament_sequence.json",
                }
                with zipfile.ZipFile(raw_3mf, "r") as zin, zipfile.ZipFile(
                    out_3mf, "w", compression=zipfile.ZIP_DEFLATED
                ) as zout:
                    for item in zin.infolist():
                        if item.filename not in skip_entries:
                            zout.writestr(item, zin.read(item.filename))
            else:
                raise RuntimeError("Bambu Studio CLI binary not found for multi-part .3mf arrangement.")

            if not out_3mf.exists() or out_3mf.stat().st_size == 0:
                raise RuntimeError(f"Failed to generate {out_3mf}")
            print(f"  -> Built Bambu Studio 3MF: {out_3mf.relative_to(SUITE_DIR)} ({out_3mf.stat().st_size // 1024} KB)")
            generated.append(out_3mf)

    return generated


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate MakerWorld STLs, Collages, and 3MFs.")
    parser.add_argument("--openscad-bin", default=None, help="Path to openscad CLI executable")
    parser.add_argument("--only", default=None, help="Optional substring filter for scad_file")
    parser.add_argument("--stl-only", action="store_true", help="Export STLs only (skip OpenSCAD PNGs and collages)")
    parser.add_argument("--collage-only", action="store_true", help="Rebuild 2x2 showcase collages from existing PNGs")
    parser.add_argument("--build-3mf", action="store_true", help="Generate 4 ready-to-print .3mf starter plates")
    args = parser.parse_args()

    if args.collage_only:
        count = 0
        for suite in SUITES:
            if args.only and args.only not in suite["scad_file"]:
                continue
            img_dir = EXAMPLES_DIR / suite["out_folder"] / "images"
            tiles = [
                (img_dir / f"{suite['items'][idx]['stem']}.png", suite["items"][idx]["label"])
                for idx in suite["collage_indices"]
            ]
            collage_path = img_dir / "00_showcase_grid.png"
            print(f"  -> Rebuilding 2x2 Showcase Collage: {collage_path.relative_to(SUITE_DIR)}")
            build_showcase_collage(tiles, collage_path)
            count += 1
        print(f"[DONE] Rebuilt {count} 2x2 showcase collages.")
        return 0

    openscad_bin = find_openscad_binary(args.openscad_bin)
    use_manifold = supports_manifold_backend(openscad_bin)
    print(f"[INFO] Using OpenSCAD: {openscad_bin} (Manifold backend: {use_manifold})")

    total_pngs = 0
    total_collages = 0
    total_stls = 0

    for suite in SUITES:
        if args.only and args.only not in suite["scad_file"]:
            continue
        scad_path = SUITE_DIR / suite["scad_file"]
        suite_out = EXAMPLES_DIR / suite["out_folder"]
        img_dir = suite_out / "images"
        stl_dir = suite_out / "stls"
        img_dir.mkdir(parents=True, exist_ok=True)
        stl_dir.mkdir(parents=True, exist_ok=True)

        print(f"\n=== Processing {suite['scad_file']} ===")
        rendered_items: list[tuple[Path, str]] = []

        for item in suite["items"]:
            png_path = img_dir / f"{item['stem']}.png"
            if not args.stl_only:
                print(f"  -> Rendering PNG: {png_path.relative_to(SUITE_DIR)}")
                run_openscad(
                    openscad_bin=openscad_bin,
                    use_manifold=use_manifold,
                    scad_path=scad_path,
                    out_path=png_path,
                    params=item["params"],
                    camera=item["camera"],
                )
                total_pngs += 1
            rendered_items.append((png_path, item["label"]))

            if item["export_stl"]:
                stl_path = stl_dir / f"{item['stem']}.stl"
                print(f"  -> Exporting STL: {stl_path.relative_to(SUITE_DIR)}")
                run_openscad(
                    openscad_bin=openscad_bin,
                    use_manifold=use_manifold,
                    scad_path=scad_path,
                    out_path=stl_path,
                    params=item["params"],
                )
                total_stls += 1

        if not args.stl_only:
            collage_tiles = [rendered_items[idx] for idx in suite["collage_indices"]]
            collage_path = img_dir / "00_showcase_grid.png"
            print(f"  -> Building 2x2 Showcase Collage: {collage_path.relative_to(SUITE_DIR)}")
            build_showcase_collage(collage_tiles, collage_path)
            total_collages += 1

    if args.build_3mf:
        print("\n=== Building MakerWorld Starter .3mf Print Profiles ===")
        build_makerworld_3mf_profiles(openscad_bin, use_manifold)

    print(
        f"\n[DONE] Generated {total_pngs} PNG renders, "
        f"{total_collages} 2x2 showcase collages, and {total_stls} STL files."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
