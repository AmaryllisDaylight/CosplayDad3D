"""
Builds the complete @cosplaydad3d Parametric Snowflake Studio package on Google Drive:
  G:\\My Drive\\!cosplaydad3d\\04_MakerWorld_Models\\MW_69_Parametric_Filigree_Snowflake_Generator\\
including:
  - cosplaydad_snowflake_studio.scad
  - 05_Final_STL_Under500k/ (12 curated ready-to-print .stl examples)
  - 06_Bambu_3MF_Profile/   (Ready-to-print Bambu Lab P2S .3mf plates: 8-pack 76mm & 6-pack 85mm)
  - 07_Real_Print_Photos/   (Visual reference gallery sheet of all 12 STLs + P2S plates)
  - MODEL_LISTING.md
Also mirrors cosplaydad_snowflake_studio.scad into 00_System_Scripts_And_Repo/snowflake_generator/.
"""

import json
import math
import shutil
import struct
import subprocess
import tempfile
import uuid
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
from PIL import Image, ImageDraw

OPENSCAD_BIN = r"C:\Tools\OpenSCAD-2026.11.29-x86-64\openscad.com"
BAMBU_BIN = r"C:\Program Files\Bambu Studio\bambu-studio.exe"

LOCAL_SCAD = Path(r"C:\P\CosplayDad3D\snowflake_generator\cosplaydad_snowflake_studio.scad")
LOCAL_EXPORTS = Path(r"C:\P\CosplayDad3D\snowflake_generator\sample_exports")

DRIVE_ROOT = Path(r"G:\My Drive\!cosplaydad3d")
DRIVE_REPO_MIRROR = DRIVE_ROOT / "00_System_Scripts_And_Repo" / "snowflake_generator"
MW_PROJECT_DIR = DRIVE_ROOT / "04_MakerWorld_Models" / "MW_69_Parametric_Filigree_Snowflake_Generator"
STL_DIR = MW_PROJECT_DIR / "05_Final_STL_Under500k"
PROFILE_3MF_DIR = MW_PROJECT_DIR / "06_Bambu_3MF_Profile"
GALLERY_DIR = MW_PROJECT_DIR / "07_Real_Print_Photos"

# Reference P2S .3mf saved from Kevin's Bambu Studio 02.08.02.61 for Bambu Lab P2S 0.4 nozzle
REF_P2S_3MF = (
    DRIVE_ROOT
    / "04_MakerWorld_Models"
    / "MW_59_Gators_Emblem_Pendant"
    / "06_Bambu_3MF_Profile"
    / "Gators_Emblem_Pendant_Profile.3mf"
)


def run_openscad_stl(out_stl: Path, defines: list[str]) -> None:
    has_qty = any(d.startswith("quantity=") for d in defines)
    qty_args = [] if has_qty else ["-D", "quantity=1"]
    cmd = [
        OPENSCAD_BIN,
        "--backend=Manifold",
        "--export-format=binstl",
        "-D",
        "cli_preview=true",
        *qty_args,
        *defines,
        "-o",
        str(out_stl),
        str(LOCAL_SCAD),
    ]
    subprocess.run(cmd, check=True, capture_output=True, text=True)


def inspect_binary_stl(stl_path: Path):
    with open(stl_path, "rb") as f:
        f.read(80)
        ntri = struct.unpack("<I", f.read(4))[0]
        raw = f.read()

    parent = {}

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[ra] = rb

    xs, ys, zs = [], [], []
    top_tris, mid_tris = [], []
    for i in range(0, ntri * 50, 50):
        vals = struct.unpack("<12fH", raw[i : i + 50])
        vs = [
            (round(vals[3], 3), round(vals[4], 3), round(vals[5], 3)),
            (round(vals[6], 3), round(vals[7], 3), round(vals[8], 3)),
            (round(vals[9], 3), round(vals[10], 3), round(vals[11], 3)),
        ]
        for v in vs:
            if v not in parent:
                parent[v] = v
            xs.append(v[0])
            ys.append(v[1])
            zs.append(v[2])
        union(vs[0], vs[1])
        union(vs[1], vs[2])
        if vals[2] > 0.5:
            pts2d = [(v[0], v[1]) for v in vs]
            if vals[5] < 1.2:
                mid_tris.append(pts2d)
            else:
                top_tris.append(pts2d)

    islands = len({find(v) for v in parent})
    bbox = (min(xs), max(xs), min(ys), max(ys), min(zs), max(zs))
    return ntri, islands, bbox, top_tris, mid_tris


def build_p2s_3mf_plate(
    out_3mf: Path,
    part_stls: list[Path],
    positions_xy_from_center: list[tuple[float, float]],
    part_thickness: float,
    plate_title: str,
) -> None:
    """
    Uses Bambu Studio CLI to package multi-object 3MF meshes cleanly, then sets:
      1. Exact honeycomb/grid XY placements centered on the 256x256 Bambu Lab P2S bed (128, 128)
      2. Authentic Bambu Lab P2S 0.4mm nozzle + Textured PEI + 0.20mm Arachne No-Brim settings!
    """
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        raw_3mf = tmp / "raw_bambu.3mf"
        cmd = [
            BAMBU_BIN,
            "--export-3mf",
            str(raw_3mf),
            *[str(p) for p in part_stls],
        ]
        subprocess.run(cmd, check=True, capture_output=True, text=True)

        # Load authentic P2S project_settings.config from Kevin's local Bambu Studio P2S profile
        with zipfile.ZipFile(REF_P2S_3MF, "r") as zref:
            p2s_cfg = json.loads(zref.read("Metadata/project_settings.config").decode("utf-8"))

        # Tune P2S settings specifically for crisp flat filigree snowflakes
        p2s_cfg["printer_model"] = "Bambu Lab P2S"
        p2s_cfg["printer_settings_id"] = "Bambu Lab P2S 0.4 nozzle"
        p2s_cfg["print_settings_id"] = "0.20mm Standard @BBL P2S"
        p2s_cfg["curr_bed_type"] = "Textured PEI Plate"
        p2s_cfg["layer_height"] = "0.2"
        p2s_cfg["initial_layer_print_height"] = "0.2"
        p2s_cfg["wall_generator"] = "arachne"
        p2s_cfg["detect_thin_wall"] = "1"
        p2s_cfg["brim_type"] = "no_brim"
        p2s_cfg["enable_support"] = "0"
        p2s_cfg["enable_prime_tower"] = "0"
        p2s_cfg["elefant_foot_compensation"] = "0.12"
        p2s_cfg["top_surface_pattern"] = "monotonicline"
        p2s_cfg["bottom_surface_pattern"] = "monotonic"
        p2s_cfg["sparse_infill_density"] = "100%"
        p2s_cfg["sparse_infill_pattern"] = "rectilinear"
        p2s_cfg["filament_settings_id"] = ["Bambu PLA Basic @BBL P2S"]
        p2s_cfg["filament_colour"] = ["#FFFFFF"]
        p2s_cfg["filament_type"] = ["PLA"]

        # Update <build><item transform="..."/></build> in 3D/3dmodel.model so each snowflake sits
        # at its exact collision-free Honeycomb/Grid spot on the 256x256 P2S plate (center = 128, 128)!
        with zipfile.ZipFile(raw_3mf, "r") as zin:
            model_xml = zin.read("3D/3dmodel.model").decode("utf-8")

            # Parse and update build item transforms cleanly
            ET.register_namespace("", "http://schemas.microsoft.com/3dmanufacturing/core/2015/02")
            ET.register_namespace("BambuStudio", "http://schemas.bambulab.com/package/2021")
            ET.register_namespace("p", "http://schemas.microsoft.com/3dmanufacturing/production/2015/06")
            root = ET.fromstring(model_xml)
            ns = {"m": "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"}

            for meta in root.findall("m:metadata", ns):
                if meta.attrib.get("name") == "Title":
                    meta.text = plate_title
                elif meta.attrib.get("name") == "Designer":
                    meta.text = "@CosplayDad3D"

            build_el = root.find("m:build", ns)
            items = build_el.findall("m:item", ns) if build_el is not None else []
            assert len(items) == len(positions_xy_from_center), (
                f"Expected {len(positions_xy_from_center)} build items, got {len(items)}"
            )

            z_center = 0.5 * part_thickness
            for idx, item in enumerate(items):
                dx, dy = positions_xy_from_center[idx]
                px = 128.0 + dx
                py = 128.0 + dy
                # Preserve Z height from Bambu Studio's import if present in original transform
                old_tf = item.attrib.get("transform", "").split()
                pz = float(old_tf[11]) if len(old_tf) == 12 else z_center
                item.set("transform", f"1 0 0 0 1 0 0 0 1 {px:.4f} {py:.4f} {pz:.4f}")
                item.set("printable", "1")

            updated_model_bytes = ET.tostring(root, encoding="utf-8", xml_declaration=True)

            if out_3mf.exists():
                out_3mf.unlink()

            with zipfile.ZipFile(out_3mf, "w", compression=zipfile.ZIP_DEFLATED) as zout:
                for info in zin.infolist():
                    if info.filename == "3D/3dmodel.model":
                        zout.writestr(info.filename, updated_model_bytes)
                    elif info.filename == "Metadata/project_settings.config":
                        continue
                    elif info.filename in ("Metadata/slice_info.config", "Metadata/filament_sequence.json"):
                        continue
                    else:
                        zout.writestr(info.filename, zin.read(info.filename))

                zout.writestr(
                    "Metadata/project_settings.config",
                    json.dumps(p2s_cfg, indent=4).encode("utf-8"),
                )
                slice_cfg = (
                    '<?xml version="1.0" encoding="UTF-8"?>\n'
                    "<config>\n"
                    "  <header>\n"
                    '    <header_item key="X-BBL-Client-Type" value="slicer"/>\n'
                    '    <header_item key="X-BBL-Client-Version" value="02.08.02.61"/>\n'
                    "  </header>\n"
                    "</config>\n"
                )
                zout.writestr("Metadata/slice_info.config", slice_cfg.encode("utf-8"))


def main():
    for d in (DRIVE_REPO_MIRROR, MW_PROJECT_DIR, STL_DIR, PROFILE_3MF_DIR, GALLERY_DIR, LOCAL_EXPORTS):
        d.mkdir(parents=True, exist_ok=True)

    # 1. Copy .scad to Google Drive MakerWorld folder AND Google Drive Repo Mirror
    shutil.copy2(LOCAL_SCAD, MW_PROJECT_DIR / "cosplaydad_snowflake_studio.scad")
    shutil.copy2(LOCAL_SCAD, DRIVE_REPO_MIRROR / "cosplaydad_snowflake_studio.scad")
    print(f"[OK] Synced .scad to:\n  - {MW_PROJECT_DIR / 'cosplaydad_snowflake_studio.scad'}\n  - {DRIVE_REPO_MIRROR / 'cosplaydad_snowflake_studio.scad'}")

    # 2. Build 12 diverse, showcase-ready Example STLs
    example_specs = [
        (
            "01_Victorian_Heart_Lyre_Ornament_85mm.stl",
            1,
            [
                "-D", 'generation_mode="custom_design"',
                "-D", "snowflake_diameter=85",
                "-D", "custom_hub_style=1",
                "-D", "custom_web_style=2",
                "-D", "custom_inner_scroll=1",
                "-D", "custom_outer_motif=3",
                "-D", "custom_tip_style=1",
                "-D", 'ring_style="tip_point"',
            ],
        ),
        (
            "02_Royal_Rosette_Filigree_Ornament_85mm.stl",
            1,
            [
                "-D", "quantity=1",
                "-D", "random_seed=2026",
                "-D", "single_index_override=4",
                "-D", "snowflake_diameter=85",
                "-D", 'ring_style="tip_point"',
            ],
        ),
        (
            "03_Nordic_Pine_Dendrite_Ornament_85mm.stl",
            1,
            [
                "-D", 'generation_mode="custom_design"',
                "-D", "snowflake_diameter=85",
                "-D", "custom_hub_style=2",
                "-D", "custom_web_style=1",
                "-D", "custom_inner_scroll=2",
                "-D", "custom_outer_motif=1",
                "-D", "custom_tip_style=0",
                "-D", 'ring_style="tip_point"',
            ],
        ),
        (
            "04_Diamond_Wing_Crystal_Ornament_85mm.stl",
            1,
            [
                "-D", "quantity=1",
                "-D", "random_seed=2026",
                "-D", "single_index_override=8",
                "-D", "snowflake_diameter=85",
                "-D", 'ring_style="tip_point"',
            ],
        ),
        (
            "05_Cathedral_Lancet_Lace_Ornament_95mm.stl",
            1,
            [
                "-D", 'generation_mode="custom_design"',
                "-D", "snowflake_diameter=95",
                "-D", "custom_hub_style=3",
                "-D", "custom_spine_style=1",
                "-D", "custom_web_style=3",
                "-D", "custom_inner_scroll=4",
                "-D", "custom_outer_motif=2",
                "-D", "custom_tip_style=2",
                "-D", 'ring_style="tip_point"',
            ],
        ),
        (
            "06_Keepsake_2026_Medallion_Ornament_90mm.stl",
            1,
            [
                "-D", "quantity=1",
                "-D", "random_seed=2026",
                "-D", "single_index_override=2",
                "-D", "snowflake_diameter=90",
                "-D", 'center_text="2026"',
                "-D", 'ring_style="tip_point"',
            ],
        ),
        (
            "07_8Point_Nordic_Starburst_Ornament_90mm.stl",
            1,
            [
                "-D", 'generation_mode="custom_design"',
                "-D", "arm_count=8",
                "-D", "snowflake_diameter=90",
                "-D", "custom_hub_style=4",
                "-D", "custom_web_style=2",
                "-D", "custom_inner_scroll=1",
                "-D", "custom_outer_motif=3",
                "-D", "custom_tip_style=1",
                "-D", 'ring_style="tip_point"',
            ],
        ),
        (
            "08_Valley_Shoulder_Ring_Ornament_85mm.stl",
            1,
            [
                "-D", "quantity=1",
                "-D", "random_seed=2026",
                "-D", "single_index_override=1",
                "-D", "snowflake_diameter=85",
                "-D", 'ring_style="valley_collar"',
            ],
        ),
        (
            "09_Dual_Ring_Garland_Chain_Snowflake_80mm.stl",
            1,
            [
                "-D", "quantity=1",
                "-D", "random_seed=2026",
                "-D", "single_index_override=4",
                "-D", "snowflake_diameter=80",
                "-D", 'ring_style="dual_garland"',
            ],
        ),
        (
            "10_Pure_No_Ring_Window_Snowflake_90mm.stl",
            1,
            [
                "-D", "quantity=1",
                "-D", "random_seed=2026",
                "-D", "single_index_override=7",
                "-D", "snowflake_diameter=90",
                "-D", 'ring_style="none"',
            ],
        ),
        (
            "11_KidSafe_Chunky_Sturdy_Ornament_80mm.stl",
            1,
            [
                "-D", "quantity=1",
                "-D", 'style_family="bold_chunky"',
                "-D", "random_seed=777",
                "-D", "snowflake_diameter=80",
                "-D", "thickness=2.6",
                "-D", 'ring_style="tip_point"',
            ],
        ),
        (
            "12_Giant_Window_Centerpiece_Ornament_210mm.stl",
            1,
            [
                "-D", 'generation_mode="custom_design"',
                "-D", "snowflake_diameter=210",
                "-D", "thickness=2.8",
                "-D", "custom_hub_style=2",
                "-D", "custom_spine_style=1",
                "-D", "custom_web_style=2",
                "-D", "custom_inner_scroll=4",
                "-D", "custom_outer_motif=3",
                "-D", "custom_tip_style=1",
                "-D", 'ring_style="tip_point"',
                "-D", "ring_inner_diameter=5.0",
            ],
        ),
    ]

    cols, rows = 4, 3
    cell = 460
    sheet = Image.new("RGB", (cols * cell, rows * cell), (246, 248, 252))
    draw = ImageDraw.Draw(sheet)

    for idx, (fname, exp_islands, defines) in enumerate(example_specs):
        out_p = STL_DIR / fname
        run_openscad_stl(out_p, defines)
        shutil.copy2(out_p, LOCAL_EXPORTS / fname)
        ntri, islands, bb, top_t, mid_t = inspect_binary_stl(out_p)
        wx, wy, wz = bb[1] - bb[0], bb[3] - bb[2], bb[5] - bb[4]
        assert islands == exp_islands, f"{fname}: expected {exp_islands} islands, got {islands}"
        print(f"  [STL {idx+1:02d}] {fname}: {ntri:,} tris | islands={islands} | {wx:.1f} x {wy:.1f} x {wz:.1f} mm")

        cx = (idx % cols) * cell + cell // 2
        cy = (idx // cols) * cell + cell // 2 + 14
        mx, my = 0.5 * (bb[0] + bb[1]), 0.5 * (bb[2] + bb[3])
        scale = 370.0 / max(wx, wy)
        for pts in mid_t:
            draw.polygon([(cx + (p[0] - mx) * scale, cy - (p[1] - my) * scale) for p in pts], fill=(150, 180, 220))
        for pts in top_t:
            draw.polygon([(cx + (p[0] - mx) * scale, cy - (p[1] - my) * scale) for p in pts], fill=(32, 54, 88))
        short_lbl = fname.replace(".stl", "")[:38]
        draw.text(((idx % cols) * cell + 12, (idx // cols) * cell + 10), f"{short_lbl}\n({wx:.0f}x{wy:.0f}x{wz:.1f}mm)", fill=(20, 24, 32))

    gallery_path = GALLERY_DIR / "01_12_Example_Snowflake_STLs_Sheet.png"
    sheet.save(gallery_path)
    print(f"[OK] Saved 12-example visual contact sheet: {gallery_path}")

    # 3. Build Ready-to-Print Bambu Lab P2S .3MF Plates!
    #    Plate A: 8-Pack of 76mm Unique Heirloom Snowflakes in Staggered 3-2-3 Honeycomb on 256x256 P2S!
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)

        # Generate 8 unique 76mm snowflakes centered at (0,0)
        p8_stls = []
        for i in range(8):
            sp = tmp / f"Snowflake_76mm_Design_{i+1:02d}.stl"
            run_openscad_stl(
                sp,
                [
                    "-D", "quantity=1",
                    "-D", "random_seed=2026",
                    "-D", f"single_index_override={i}",
                    "-D", "snowflake_diameter=76",
                    "-D", "thickness=2.0",
                    "-D", 'ring_style="tip_point"',
                ],
            )
            p8_stls.append(sp)

        # Exact 3 - 2 - 3 Honeycomb coordinates on 256x256 P2S bed (generous ~5-6mm air clearance around every ornament!)
        px_76 = 78.0
        py_76 = 76.5
        coords_8pack = [
            (-px_76, +py_76), (0.0, +py_76), (+px_76, +py_76),
            (-0.5 * px_76, 0.0), (+0.5 * px_76, 0.0),
            (-px_76, -py_76), (0.0, -py_76), (+px_76, -py_76),
        ]

        out_3mf_8 = PROFILE_3MF_DIR / "Snowflake_Ornaments_8Pack_76mm_Bambu_P2S.3mf"
        build_p2s_3mf_plate(
            out_3mf=out_3mf_8,
            part_stls=p8_stls,
            positions_xy_from_center=coords_8pack,
            part_thickness=2.0,
            plate_title="CosplayDad3D_8Pack_Unique_Snowflakes_P2S",
        )
        shutil.copy2(out_3mf_8, LOCAL_EXPORTS / out_3mf_8.name)
        print(f"[OK] Built P2S 8-Pack 3MF: {out_3mf_8} ({out_3mf_8.stat().st_size // 1024} KB)")

        # Plate B: 6-Pack of Full-Size 85mm Unique Heirloom Snowflakes (3 x 2 Grid on 256x256 P2S!)
        p6_stls = []
        for i in range(6):
            sp = tmp / f"Snowflake_85mm_Design_{i+1:02d}.stl"
            run_openscad_stl(
                sp,
                [
                    "-D", "quantity=1",
                    "-D", "random_seed=2026",
                    "-D", f"single_index_override={i + 1}",
                    "-D", "snowflake_diameter=85",
                    "-D", "thickness=2.0",
                    "-D", 'ring_style="tip_point"',
                ],
            )
            p6_stls.append(sp)

        px_85 = 81.5
        py_85 = 56.0
        coords_6pack = [
            (-px_85, +py_85), (0.0, +py_85), (+px_85, +py_85),
            (-px_85, -py_85), (0.0, -py_85), (+px_85, -py_85),
        ]

        out_3mf_6 = PROFILE_3MF_DIR / "Snowflake_Ornaments_6Pack_85mm_Bambu_P2S.3mf"
        build_p2s_3mf_plate(
            out_3mf=out_3mf_6,
            part_stls=p6_stls,
            positions_xy_from_center=coords_6pack,
            part_thickness=2.0,
            plate_title="CosplayDad3D_6Pack_85mm_Snowflakes_P2S",
        )
        shutil.copy2(out_3mf_6, LOCAL_EXPORTS / out_3mf_6.name)
        print(f"[OK] Built P2S 6-Pack 3MF: {out_3mf_6} ({out_3mf_6.stat().st_size // 1024} KB)")

    # 4. Render a visual top-down verification preview of BOTH Bambu Lab P2S 3MF build plates!
    plate_img = Image.new("RGB", (1440, 740), (244, 246, 250))
    pdraw = ImageDraw.Draw(plate_img)

    for idx, p3mf in enumerate([out_3mf_8, out_3mf_6]):
        cx0 = idx * 720 + 360
        cy0 = 385
        scale = 620.0 / 256.0
        # Draw 256x256 P2S Textured PEI bed
        pdraw.rounded_rectangle(
            [cx0 - 128 * scale, cy0 - 128 * scale, cx0 + 128 * scale, cy0 + 128 * scale],
            radius=16,
            fill=(46, 50, 56),
            outline=(110, 118, 130),
            width=3,
        )
        # Grid lines every 32mm
        for g in range(-96, 128, 32):
            pdraw.line([cx0 + g * scale, cy0 - 128 * scale, cx0 + g * scale, cy0 + 128 * scale], fill=(60, 65, 72), width=1)
            pdraw.line([cx0 - 128 * scale, cy0 + g * scale, cx0 + 128 * scale, cy0 + g * scale], fill=(60, 65, 72), width=1)

        with zipfile.ZipFile(p3mf, "r") as z:
            root = ET.fromstring(z.read("3D/3dmodel.model").decode("utf-8"))
            ns = {
                "m": "http://schemas.microsoft.com/3dmanufacturing/core/2015/02",
                "p": "http://schemas.microsoft.com/3dmanufacturing/production/2015/06",
            }
            # Map top-level object id -> component path & objectid
            comp_map = {}
            for obj in root.findall("m:resources/m:object", ns):
                oid = obj.attrib["id"]
                comp = obj.find("m:components/m:component", ns)
                if comp is not None:
                    cpath = comp.attrib.get("{http://schemas.microsoft.com/3dmanufacturing/production/2015/06}path", "").lstrip("/")
                    comp_map[oid] = cpath

            all_x, all_y = [], []
            for item in root.findall("m:build/m:item", ns):
                oid = item.attrib["objectid"]
                tf = [float(v) for v in item.attrib["transform"].split()]
                tx, ty = tf[9], tf[10]
                cpath = comp_map[oid]
                sub_root = ET.fromstring(z.read(cpath).decode("utf-8"))
                verts = [
                    (float(v.attrib["x"]), float(v.attrib["y"]), float(v.attrib["z"]))
                    for v in sub_root.findall(".//m:vertex", ns)
                ]
                for tri in sub_root.findall(".//m:triangle", ns):
                    v1 = verts[int(tri.attrib["v1"])]
                    v2 = verts[int(tri.attrib["v2"])]
                    v3 = verts[int(tri.attrib["v3"])]
                    # Top face check via 2D cross product (counter-clockwise at z = max)
                    if v1[2] > 0.5 and v2[2] > 0.5 and v3[2] > 0.5:
                        ux, uy = v2[0] - v1[0], v2[1] - v1[1]
                        vx, vy = v3[0] - v1[0], v3[1] - v1[1]
                        if (ux * vy - uy * vx) > 0:
                            pts = [
                                (cx0 + (tx + v[0] - 128.0) * scale, cy0 - (ty + v[1] - 128.0) * scale)
                                for v in (v1, v2, v3)
                            ]
                            for v in (v1, v2, v3):
                                all_x.append(tx + v[0])
                                all_y.append(ty + v[1])
                            pdraw.polygon(pts, fill=(242, 246, 252))

            print(
                f"  [3MF VERIFY] {p3mf.name}: X=[{min(all_x):.1f} .. {max(all_x):.1f} mm], "
                f"Y=[{min(all_y):.1f} .. {max(all_y):.1f} mm] on 256x256 P2S plate!"
            )
            assert min(all_x) >= 4.0 and max(all_x) <= 252.0, f"X out of P2S bounds: {min(all_x)}..{max(all_x)}"
            assert min(all_y) >= 4.0 and max(all_y) <= 252.0, f"Y out of P2S bounds: {min(all_y)}..{max(all_y)}"
            pdraw.text((idx * 720 + 36, 18), f"{p3mf.name} (Bambu Lab P2S 256x256 Textured PEI)", fill=(20, 24, 32))

    p3mf_preview = GALLERY_DIR / "02_Bambu_P2S_3MF_Plates_Preview.png"
    plate_img.save(p3mf_preview)
    print(f"[OK] Saved P2S 3MF plate verification render: {p3mf_preview}")

    # 5. Write MODEL_LISTING.md inside MW_69
    listing_md = """# MW_69 — Parametric Filigree Snowflake & Christmas Ornament Generator (.SCAD)

## Folder Contents (`G:\\My Drive\\!cosplaydad3d\\04_MakerWorld_Models\\MW_69_Parametric_Filigree_Snowflake_Generator\\`)
- **`cosplaydad_snowflake_studio.scad`** — Upload this file to **MakerWorld Parametric Model Maker (PMM v0.10.0+)**.
- **`05_Final_STL_Under500k/`** — 12 curated ready-to-print `.stl` examples (Victorian Heart-Lyre, Royal Rosette, Nordic Pine Dendrite, Diamond Wing Crystal, Cathedral Lancet Lace, `2026` Keepsake Medallion, 8-Point Starburst, Side Shoulder Ring, Dual Garland Chain, No-Ring Window Cling, Kid-Safe Sturdy, and `210 mm` Giant Window Centerpiece).
- **`06_Bambu_3MF_Profile/`** — Ready-to-print **Bambu Lab P2S (`256×256`, `0.4mm nozzle`, `Textured PEI Plate`, `0.20mm Standard @BBL P2S`, `Arachne`, `No Brim`)** `.3mf` build plates:
  - `Snowflake_Ornaments_8Pack_76mm_Bambu_P2S.3mf` (8 unique `76 mm` ornaments nested in a `3-2-3` honeycomb)
  - `Snowflake_Ornaments_6Pack_85mm_Bambu_P2S.3mf` (6 unique full-size `85 mm` ornaments)
- **`07_Real_Print_Photos/`** — Visual reference sheets of all 12 STLs and the two P2S `.3mf` plates.

## Recommended Bambu Lab P2S Print Settings (Pre-Configured in `.3mf`)
- **Printer / Bed**: `Bambu Lab P2S 0.4 nozzle` — `Textured PEI Plate` (let plate cool 2 minutes before flexing so thin filigree pops right off flat!)
- **Layer Height**: `0.20 mm` (`10` solid layers at `2.0 mm` thickness)
- **Wall Generator**: `Arachne` (`Detect thin walls` ON)
- **Brim / Supports**: `No Brim`, `0 Supports`
"""
    (MW_PROJECT_DIR / "MODEL_LISTING.md").write_text(listing_md, encoding="utf-8")
    print("[DONE] Complete Google Drive MW_69 package built & verified!")


if __name__ == "__main__":
    main()
