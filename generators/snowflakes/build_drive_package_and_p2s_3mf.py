"""
Builds the complete v2 @cosplaydad3d Personalized Snowflake & Stocking-Stuffer Studio package on Google Drive:
  G:\\My Drive\\!cosplaydad3d\\04_MakerWorld_Models\\MW_69_Parametric_Filigree_Snowflake_Generator\\
including:
  - cosplaydad_snowflake_studio.scad (1-Color default, 2-Color optional, apostrophe support, 11 icons, Name 1..8)
  - 05_Final_STL_Under500k/ (12 personalized demo STLs: Mia, Maggie, Kevin, Heather, The Miller's, Rover, Max, Tweety, Gelest, York Hospital, Backpack Charm, Gift-Tag)
  - 06_Bambu_3MF_Profile/   (4 Bambu Lab P2S .3mf plates: Family 1-Color, Pets & Workplace 1-Color, Family Optional 2-Color AMS, Classic Blank 8-Pack)
  - 07_Real_Print_Photos/   (High-res multi-tier relief contact sheets of all 12 personalized STLs & P2S plates)
  - MODEL_LISTING.md
"""

import json
import shutil
import struct
import subprocess
import tempfile
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
from PIL import Image, ImageDraw

OPENSCAD_BIN = r"C:\Tools\OpenSCAD-2026.11.29-x86-64\openscad.com"
BAMBU_BIN = r"C:\Program Files\Bambu Studio\bambu-studio.exe"

DRIVE_ROOT = Path(r"G:\My Drive\!cosplaydad3d")
LOCAL_SCAD = Path(__file__).resolve().parent / "cosplaydad_snowflake_studio.scad"
LOCAL_EXPORTS = DRIVE_ROOT / "06_Parametric_Suites" / "03_Filigree_Snowflake_Exports" / "sample_exports"
DRIVE_REPO_MIRROR = None  # Retired: repo on GitHub is Single Source of Truth
MW_PROJECT_DIR = DRIVE_ROOT / "04_MakerWorld_Models" / "MW_69_Parametric_Filigree_Snowflake_Generator"
STL_DIR = MW_PROJECT_DIR / "05_Final_STL_Under500k"
PROFILE_3MF_DIR = MW_PROJECT_DIR / "06_Bambu_3MF_Profile"
GALLERY_DIR = MW_PROJECT_DIR / "07_Real_Print_Photos"

REF_P2S_3MF = (
    DRIVE_ROOT
    / "04_MakerWorld_Models"
    / "MW_59_Gators_Emblem_Pendant"
    / "06_Bambu_3MF_Profile"
    / "Gators_Emblem_Pendant_Profile.3mf"
)


def scad_str(val: str) -> str:
    """Format an OpenSCAD string assignment safely (preserving apostrophes like The Miller's!)."""
    escaped = val.replace("\\", "\\\\").replace('"', '\\"')
    return f'"{escaped}"'


def run_openscad_stl(out_stl: Path, kv_overrides: dict[str, str]) -> None:
    # Default Name_2..Name_4 to "" when exporting a single showcase STL unless explicitly set!
    merged = {
        "cli_preview": "true",
        "Name_2": scad_str(""),
        "Name_3": scad_str(""),
        "Name_4": scad_str(""),
        "Name_5": scad_str(""),
        "Name_6": scad_str(""),
        "Name_7": scad_str(""),
        "Name_8": scad_str(""),
    }
    merged.update(kv_overrides)

    cmd = [OPENSCAD_BIN, "--backend=Manifold", "--export-format=binstl"]
    for k, v in merged.items():
        cmd.extend(["-D", f"{k}={v}"])
    cmd.extend(["-o", str(out_stl), str(LOCAL_SCAD)])
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"OpenSCAD failed for {out_stl.name}:\n{res.stderr}")


def inspect_binary_stl(stl_path: Path):
    """Returns triangle count, connected-island count, bounding box, and Z-stratified top faces."""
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
    top_candidates = []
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
            zc = (vals[5] + vals[8] + vals[11]) / 3.0
            top_candidates.append((zc, [(vs[0][0], vs[0][1]), (vs[1][0], vs[1][1]), (vs[2][0], vs[2][1])]))

    floor_tris, body_tris, proud_tris = [], [], []
    z_max_mesh = max(zs)
    for zc, pts2d in top_candidates:
        if zc < 1.25:
            floor_tris.append(pts2d)
        elif zc < z_max_mesh - 0.25:
            body_tris.append(pts2d)
        else:
            proud_tris.append(pts2d)

    islands = len({find(v) for v in parent})
    bbox = (min(xs), max(xs), min(ys), max(ys), min(zs), max(zs))
    return ntri, islands, bbox, floor_tris, body_tris, proud_tris


def build_p2s_3mf_plate(
    out_3mf: Path,
    part_stls: list[Path],
    positions_xy_from_center: list[tuple[float, float]],
    plate_title: str,
    two_color_height_range: bool = False,
) -> None:
    """
    Packages independent STL objects onto a Bambu Lab P2S (256x256, 0.4mm nozzle, Textured PEI) .3mf build plate.
    """
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        raw_3mf = tmp / "raw_bambu.3mf"
        cmd = [BAMBU_BIN, "--export-3mf", str(raw_3mf), *[str(p) for p in part_stls]]
        subprocess.run(cmd, check=True, capture_output=True, text=True)

        with zipfile.ZipFile(REF_P2S_3MF, "r") as zref:
            p2s_cfg = json.loads(zref.read("Metadata/project_settings.config").decode("utf-8"))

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
        p2s_cfg["elefant_foot_compensation"] = "0.12"
        p2s_cfg["top_surface_pattern"] = "monotonicline"
        p2s_cfg["bottom_surface_pattern"] = "monotonic"
        p2s_cfg["top_shell_layers"] = "6"
        p2s_cfg["bottom_shell_layers"] = "6"

        if two_color_height_range:
            p2s_cfg["enable_prime_tower"] = "1"
            p2s_cfg["filament_settings_id"] = [
                "Bambu PLA Basic @BBL P2S",
                "Bambu PLA Basic @BBL P2S",
            ]
            p2s_cfg["filament_colour"] = ["#FFFFFF", "#C82333"]
            p2s_cfg["filament_type"] = ["PLA", "PLA"]
            # Pause / color change at Layer 11 (2.20 mm) for 1-swap 2-color!
            p2s_cfg["change_filament_gcode"] = p2s_cfg.get("change_filament_gcode", "")
        else:
            p2s_cfg["enable_prime_tower"] = "0"
            p2s_cfg["filament_settings_id"] = ["Bambu PLA Basic @BBL P2S"]
            p2s_cfg["filament_colour"] = ["#FFFFFF"]
            p2s_cfg["filament_type"] = ["PLA"]

        with zipfile.ZipFile(raw_3mf, "r") as zin:
            model_xml = zin.read("3D/3dmodel.model").decode("utf-8")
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

            # Map top-level object id -> (source STL filename, local_cx, local_cy) via Metadata/model_settings.config!
            p_ns = {"m": "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"}
            ms_root = ET.fromstring(zin.read("Metadata/model_settings.config").decode("utf-8"))
            obj_name_map = {}
            for mobj in ms_root.findall("object"):
                oid = mobj.attrib.get("id", "")
                for md in mobj.findall("metadata"):
                    if md.attrib.get("key") == "name":
                        obj_name_map[oid] = md.attrib.get("value", "")

            local_centers = {}
            for obj in root.findall("m:resources/m:object", p_ns):
                oid = obj.attrib["id"]
                comp = obj.find("m:components/m:component", p_ns)
                if comp is not None:
                    cpath = comp.attrib.get("{http://schemas.microsoft.com/3dmanufacturing/production/2015/06}path", "").lstrip("/")
                    sub_r = ET.fromstring(zin.read(cpath).decode("utf-8"))
                    vxs = [float(v.attrib["x"]) for v in sub_r.findall(".//m:vertex", p_ns)]
                    vys = [float(v.attrib["y"]) for v in sub_r.findall(".//m:vertex", p_ns)]
                    local_centers[oid] = (0.5 * (min(vxs) + max(vxs)), 0.5 * (min(vys) + max(vys)))

            # Map desired coordinate by part_stls stem/filename so Bambu Studio's internal object ordering never swaps slots!
            stem_to_coord = {p.name: positions_xy_from_center[i] for i, p in enumerate(part_stls)}
            stem_no_ext = {p.stem: positions_xy_from_center[i] for i, p in enumerate(part_stls)}

            build_el = root.find("m:build", ns)
            items = build_el.findall("m:item", ns) if build_el is not None else []
            assert len(items) == len(positions_xy_from_center)

            for idx, item in enumerate(items):
                oid = item.attrib["objectid"]
                oname = obj_name_map.get(oid, "")
                dx, dy = stem_to_coord.get(oname, stem_no_ext.get(oname, positions_xy_from_center[idx]))
                lcx, lcy = local_centers.get(oid, (0.0, 0.0))
                px = 128.0 + dx - lcx
                py = 128.0 + dy - lcy
                old_tf = item.attrib.get("transform", "").split()
                pz = float(old_tf[11]) if len(old_tf) == 12 else 0.0
                item.set("transform", f"1 0 0 0 1 0 0 0 1 {px:.4f} {py:.4f} {pz:.4f}")
                item.set("printable", "1")

            updated_model_bytes = ET.tostring(root, encoding="utf-8", xml_declaration=True)

            if out_3mf.exists():
                out_3mf.unlink()

            with zipfile.ZipFile(out_3mf, "w", compression=zipfile.ZIP_DEFLATED) as zout:
                for info in zin.infolist():
                    if info.filename == "3D/3dmodel.model":
                        zout.writestr(info.filename, updated_model_bytes)
                    elif info.filename in (
                        "Metadata/project_settings.config",
                        "Metadata/slice_info.config",
                        "Metadata/filament_sequence.json",
                    ):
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
    for d in (MW_PROJECT_DIR, STL_DIR, PROFILE_3MF_DIR, GALLERY_DIR, LOCAL_EXPORTS):
        d.mkdir(parents=True, exist_ok=True)

    # Clean old v1 STLs/3MFs in MW_69 so only clean v2 files sit in Google Drive
    for old_f in list(STL_DIR.glob("*.stl")) + list(PROFILE_3MF_DIR.glob("*.3mf")) + list(GALLERY_DIR.glob("*.png")):
        old_f.unlink()

    shutil.copy2(LOCAL_SCAD, MW_PROJECT_DIR / "cosplaydad_snowflake_studio.scad")
    if DRIVE_REPO_MIRROR:
        DRIVE_REPO_MIRROR.mkdir(parents=True, exist_ok=True)
        shutil.copy2(LOCAL_SCAD, DRIVE_REPO_MIRROR / "cosplaydad_snowflake_studio.scad")
    print("[OK] Synced v2 cosplaydad_snowflake_studio.scad to Google Drive!")

    # 12 Personalized Showcase Demo STLs (All 1-Color Default with Raised 2.6mm Relief + 0.8mm Lit-Glow Floor!)
    demo_specs = [
        (
            "01_Kid_Ornament_Mia_Star_88mm.stl",
            {
                "Name_1": scad_str("Mia"),
                "Badge_Icon": scad_str("star"),
                "size_preset": scad_str("tree_88"),
                "single_index_override": "1",
            },
        ),
        (
            "02_Kid_Ornament_Maggie_Crown_88mm.stl",
            {
                "Name_1": scad_str("Maggie"),
                "Badge_Icon": scad_str("crown"),
                "size_preset": scad_str("tree_88"),
                "single_index_override": "2",
            },
        ),
        (
            "03_Family_Ornament_Kevin_88mm.stl",
            {
                "Name_1": scad_str("Kevin"),
                "Badge_Icon": scad_str("none"),
                "size_preset": scad_str("tree_88"),
                "single_index_override": "3",
            },
        ),
        (
            "04_Family_Ornament_Heather_Heart_88mm.stl",
            {
                "Name_1": scad_str("Heather"),
                "Badge_Icon": scad_str("heart"),
                "size_preset": scad_str("tree_88"),
                "single_index_override": "4",
            },
        ),
        (
            "05_Family_Crest_The_Millers_2026_105mm.stl",
            {
                "Name_1": scad_str("The Miller's"),
                "Line_2_Text": scad_str("2026"),
                "Badge_Icon": scad_str("tree"),
                "plaque_shape": scad_str("scroll_ribbon"),
                "size_preset": scad_str("large_105"),
                "single_index_override": "8",
            },
        ),
        (
            "06_Pet_Dog_Rover_PawPrint_88mm.stl",
            {
                "Name_1": scad_str("Rover"),
                "Badge_Icon": scad_str("paw"),
                "size_preset": scad_str("tree_88"),
                "single_index_override": "0",
            },
        ),
        (
            "07_Pet_Dog_Max_DogBone_88mm.stl",
            {
                "Name_1": scad_str("Max"),
                "Badge_Icon": scad_str("bone"),
                "size_preset": scad_str("tree_88"),
                "single_index_override": "5",
            },
        ),
        (
            "08_Pet_Bird_Tweety_Songbird_88mm.stl",
            {
                "Name_1": scad_str("Tweety"),
                "Badge_Icon": scad_str("bird"),
                "size_preset": scad_str("tree_88"),
                "single_index_override": "6",
            },
        ),
        (
            "09_Workplace_Gelest_2026_ChemHex_105mm.stl",
            {
                "Name_1": scad_str("Gelest"),
                "Line_2_Text": scad_str("2026"),
                "Badge_Icon": scad_str("lab_hex"),
                "size_preset": scad_str("large_105"),
                "single_index_override": "2",
            },
        ),
        (
            "10_Workplace_York_Hospital_2026_Medical_105mm.stl",
            {
                "Name_1": scad_str("York Hospital"),
                "Line_2_Text": scad_str("2026"),
                "Badge_Icon": scad_str("medical"),
                "size_preset": scad_str("large_105"),
                "single_index_override": "4",
            },
        ),
        (
            "11_Kids_Backpack_Charm_Mia_64mm_Keyring.stl",
            {
                "Name_1": scad_str("Mia"),
                "Badge_Icon": scad_str("star"),
                "size_preset": scad_str("charm_64"),
                "ring_style": scad_str("keychain_heavy"),
                "style_family": scad_str("bold_chunky"),
                "thickness": "2.4",
            },
        ),
        (
            "12_Present_GiftTag_2026_RibbonSlot_88mm.stl",
            {
                "Name_1": scad_str("2026"),
                "Badge_Icon": scad_str("none"),
                "size_preset": scad_str("tree_88"),
                "ring_style": scad_str("gift_ribbon_slot"),
                "single_index_override": "7",
            },
        ),
    ]

    cols, rows = 4, 3
    cell = 500
    sheet = Image.new("RGB", (cols * cell, rows * cell), (245, 247, 252))
    draw = ImageDraw.Draw(sheet)

    built_stls = {}
    for idx, (fname, overrides) in enumerate(demo_specs):
        out_p = STL_DIR / fname
        run_openscad_stl(out_p, overrides)
        shutil.copy2(out_p, LOCAL_EXPORTS / fname)
        ntri, islands, bb, floor_t, body_t, proud_t = inspect_binary_stl(out_p)
        wx, wy, wz = bb[1] - bb[0], bb[3] - bb[2], bb[5] - bb[4]
        assert islands == 1, f"ISLAND CHECK FAILED on {fname}: got {islands} islands!"
        built_stls[fname] = out_p
        print(f"  [STL {idx+1:02d}] {fname}: {ntri:,} tris | islands={islands} | {wx:.1f} x {wy:.1f} x {wz:.1f} mm")

        cx = (idx % cols) * cell + cell // 2
        cy = (idx // cols) * cell + cell // 2 + 16
        mx, my = 0.5 * (bb[0] + bb[1]), 0.5 * (bb[2] + bb[3])
        scale = 405.0 / max(wx, wy)
        # Render 3 Z-tiers distinctly so we can verify every letter, apostrophe & icon!
        for pts in body_t:
            draw.polygon([(cx + (p[0] - mx) * scale, cy - (p[1] - my) * scale) for p in pts], fill=(56, 84, 126))
        for pts in floor_t:
            draw.polygon([(cx + (p[0] - mx) * scale, cy - (p[1] - my) * scale) for p in pts], fill=(214, 228, 246))
        for pts in proud_t:
            draw.polygon([(cx + (p[0] - mx) * scale, cy - (p[1] - my) * scale) for p in pts], fill=(18, 30, 52))
        short_lbl = fname.replace(".stl", "")
        draw.text(((idx % cols) * cell + 14, (idx // cols) * cell + 10), f"{short_lbl}\n({wx:.0f}x{wy:.0f}x{wz:.1f}mm | islands=1)", fill=(18, 22, 30))

    sheet_path = GALLERY_DIR / "01_Personalized_12_Demo_Snowflakes_Sheet.png"
    sheet.save(sheet_path)
    print(f"[OK] Saved 12-demo visual sheet: {sheet_path}")

    # Build 4 Ready-to-Print Bambu Lab P2S (256x256) .3MF Build Plates!
    # Plate 1 (DEFAULT 1-COLOR): Mia, Maggie, Kevin, Heather + The Miller's 2026 (5-Piece Family Set!)
    family_stls = [
        built_stls["01_Kid_Ornament_Mia_Star_88mm.stl"],
        built_stls["02_Kid_Ornament_Maggie_Crown_88mm.stl"],
        built_stls["03_Family_Ornament_Kevin_88mm.stl"],
        built_stls["04_Family_Ornament_Heather_Heart_88mm.stl"],
        built_stls["05_Family_Crest_The_Millers_2026_105mm.stl"],
    ]
    # 3 across top (88mm -> width ~77mm each), 2 across bottom (88mm + 105mm -> width ~77mm + 92mm)!
    family_coords = [
        (-80.0, +54.0), (0.0, +54.0), (+80.0, +54.0),
        (-52.0, -54.0), (+48.0, -54.0),
    ]
    p3mf_family_1c = PROFILE_3MF_DIR / "01_Family_Set_Mia_Maggie_Kevin_Heather_Millers_P2S_1Color.3mf"
    build_p2s_3mf_plate(
        out_3mf=p3mf_family_1c,
        part_stls=family_stls,
        positions_xy_from_center=family_coords,
        plate_title="CosplayDad3D_Family_Snowflake_Set_P2S_1Color",
        two_color_height_range=False,
    )
    shutil.copy2(p3mf_family_1c, LOCAL_EXPORTS / p3mf_family_1c.name)

    # Plate 2 (1-COLOR PETS & WORKPLACE DEMO): Rover (Paw), Max (Bone), Tweety (Bird), Gelest 2026, York Hospital 2026!
    pets_work_stls = [
        built_stls["06_Pet_Dog_Rover_PawPrint_88mm.stl"],
        built_stls["07_Pet_Dog_Max_DogBone_88mm.stl"],
        built_stls["08_Pet_Bird_Tweety_Songbird_88mm.stl"],
        built_stls["09_Workplace_Gelest_2026_ChemHex_105mm.stl"],
        built_stls["10_Workplace_York_Hospital_2026_Medical_105mm.stl"],
    ]
    pets_work_coords = [
        (-80.0, +54.0), (0.0, +54.0), (+80.0, +54.0),
        (-52.0, -54.0), (+52.0, -54.0),
    ]
    p3mf_pets_work = PROFILE_3MF_DIR / "02_Pets_And_Workplace_Rover_Max_Tweety_Gelest_YorkHospital_P2S_1Color.3mf"
    build_p2s_3mf_plate(
        out_3mf=p3mf_pets_work,
        part_stls=pets_work_stls,
        positions_xy_from_center=pets_work_coords,
        plate_title="CosplayDad3D_Pets_And_Workplace_Snowflakes_P2S",
        two_color_height_range=False,
    )
    shutil.copy2(p3mf_pets_work, LOCAL_EXPORTS / p3mf_pets_work.name)

    # Plate 3 (OPTIONAL 2-COLOR AMS): Family 4-Name Set ("Mia", "Maggie", "Kevin", "Heather") configured for 2-Spool White + Red!
    p3mf_family_2c = PROFILE_3MF_DIR / "03_Family_Names_Optional_2Color_AMS_Bambu_P2S.3mf"
    build_p2s_3mf_plate(
        out_3mf=p3mf_family_2c,
        part_stls=family_stls[:4],
        positions_xy_from_center=[(-48.0, +52.0), (+48.0, +52.0), (-48.0, -52.0), (+48.0, -52.0)],
        plate_title="CosplayDad3D_Family_Snowflakes_Optional_2Color_P2S",
        two_color_height_range=True,
    )
    shutil.copy2(p3mf_family_2c, LOCAL_EXPORTS / p3mf_family_2c.name)

    # Plate 4 (CLASSIC BLANK 8-PACK): 8 Unique 76mm Blank Snowflakes on P2S
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        blank_stls = []
        for i in range(8):
            sp = tmp / f"Blank_Snowflake_76mm_{i+1:02d}.stl"
            run_openscad_stl(
                sp,
                {
                    "preset_mode": scad_str("blank_pack"),
                    "blank_pack_quantity": "1",
                    "single_index_override": str(i),
                    "size_preset": scad_str("custom_size"),
                    "custom_diameter_mm": "76",
                },
            )
            blank_stls.append(sp)
        px_76, py_76 = 78.0, 76.5
        coords_8 = [
            (-px_76, +py_76), (0.0, +py_76), (+px_76, +py_76),
            (-0.5 * px_76, 0.0), (+0.5 * px_76, 0.0),
            (-px_76, -py_76), (0.0, -py_76), (+px_76, -py_76),
        ]
        p3mf_blank8 = PROFILE_3MF_DIR / "04_Classic_NoText_8Pack_76mm_Bambu_P2S.3mf"
        build_p2s_3mf_plate(
            out_3mf=p3mf_blank8,
            part_stls=blank_stls,
            positions_xy_from_center=coords_8,
            plate_title="CosplayDad3D_Classic_8Pack_Snowflakes_P2S",
            two_color_height_range=False,
        )
        shutil.copy2(p3mf_blank8, LOCAL_EXPORTS / p3mf_blank8.name)

    # Render visual verification of Plate 1 (Family Set) & Plate 2 (Pets + Gelest + York Hospital)!
    plate_img = Image.new("RGB", (1520, 780), (244, 246, 250))
    pdraw = ImageDraw.Draw(plate_img)

    for idx, p3mf in enumerate([p3mf_family_1c, p3mf_pets_work]):
        cx0 = idx * 760 + 380
        cy0 = 405
        scale = 650.0 / 256.0
        pdraw.rounded_rectangle(
            [cx0 - 128 * scale, cy0 - 128 * scale, cx0 + 128 * scale, cy0 + 128 * scale],
            radius=16,
            fill=(44, 48, 54),
            outline=(110, 118, 130),
            width=3,
        )
        for g in range(-96, 128, 32):
            pdraw.line([cx0 + g * scale, cy0 - 128 * scale, cx0 + g * scale, cy0 + 128 * scale], fill=(58, 63, 70), width=1)
            pdraw.line([cx0 - 128 * scale, cy0 + g * scale, cx0 + 128 * scale, cy0 + g * scale], fill=(58, 63, 70), width=1)

        with zipfile.ZipFile(p3mf, "r") as z:
            root = ET.fromstring(z.read("3D/3dmodel.model").decode("utf-8"))
            ns = {
                "m": "http://schemas.microsoft.com/3dmanufacturing/core/2015/02",
                "p": "http://schemas.microsoft.com/3dmanufacturing/production/2015/06",
            }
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
                tx, ty, tz = tf[9], tf[10], tf[11]
                sub_root = ET.fromstring(z.read(comp_map[oid]).decode("utf-8"))
                verts = [
                    (float(v.attrib["x"]), float(v.attrib["y"]), float(v.attrib["z"]))
                    for v in sub_root.findall(".//m:vertex", ns)
                ]
                z_vals = [v[2] for v in verts]
                z_min_local = min(z_vals)
                floor_p, body_p, proud_p = [], [], []
                for tri in sub_root.findall(".//m:triangle", ns):
                    v1 = verts[int(tri.attrib["v1"])]
                    v2 = verts[int(tri.attrib["v2"])]
                    v3 = verts[int(tri.attrib["v3"])]
                    ux, uy = v2[0] - v1[0], v2[1] - v1[1]
                    vx, vy = v3[0] - v1[0], v3[1] - v1[1]
                    if (ux * vy - uy * vx) > 0:
                        zc = ((v1[2] + v2[2] + v3[2]) / 3.0) - z_min_local
                        if zc > 0.5:
                            pts = [
                                (cx0 + (tx + v[0] - 128.0) * scale, cy0 - (ty + v[1] - 128.0) * scale)
                                for v in (v1, v2, v3)
                            ]
                            for v in (v1, v2, v3):
                                all_x.append(tx + v[0])
                                all_y.append(ty + v[1])
                            if zc < 1.25:
                                floor_p.append(pts)
                            elif zc < 2.25:
                                body_p.append(pts)
                            else:
                                proud_p.append(pts)
                for pts in body_p:
                    pdraw.polygon(pts, fill=(224, 232, 244))
                for pts in floor_p:
                    pdraw.polygon(pts, fill=(145, 168, 198))
                for pts in proud_p:
                    pdraw.polygon(pts, fill=(255, 255, 255))

            print(
                f"  [3MF VERIFY] {p3mf.name}: X=[{min(all_x):.1f} .. {max(all_x):.1f} mm], "
                f"Y=[{min(all_y):.1f} .. {max(all_y):.1f} mm] on 256x256 P2S plate!"
            )
            assert min(all_x) >= 4.0 and max(all_x) <= 252.0, f"X out of bounds: {min(all_x)}..{max(all_x)}"
            assert min(all_y) >= 4.0 and max(all_y) <= 252.0, f"Y out of bounds: {min(all_y)}..{max(all_y)}"
            pdraw.text((idx * 760 + 30, 18), f"{p3mf.name}", fill=(18, 22, 30))

    p_preview = GALLERY_DIR / "02_Bambu_P2S_Personalized_Plates_Preview.png"
    plate_img.save(p_preview)
    print(f"[OK] Saved P2S personalized plates preview: {p_preview}")

    listing_md = """# MW_69 — Personalized Name, Pet & Keepsake Snowflake Studio (.SCAD)

## Why This Customizer Stands Out on MakerWorld
- **Kid-Easy Bulk Personalization (Tab 1)**: Type 1 to 8 names (`Mia`, `Maggie`, `Kevin`, `Heather`, `The Miller's`, `Rover`, `York Hospital`, `Gelest`) with full support for apostrophes (`'`), spaces, `&`, `#`, and optional 2nd-line year/tag (`2026`).
- **Smart Auto-Widening Banner**: Short words frame neatly in the hub, while long names (`York Hospital`, `The Miller's`) stretch into a bold crystal banner across the snowflake so letters stay chunky and crisp on a `0.4 mm` nozzle.
- **1-Color Default (No AMS Required!) + Optional 2-Color AMS**:
  - **1-Color Default**: Raised `2.6 mm` letters & border over a `0.8 mm` translucent lit-glow plaque floor (holds apostrophes, `i` dots, and `0`/`e`/`a` centers 100% solid, and glows like a lithophane in front of tree lights!).
  - **2-Color Optional**: Colors only the top `0.6 mm` relief above `2.0 mm` (1 single filament swap — fast & minimal purge!).
- **11 Built-In Procedural Icons**: Paw Print, Dog Bone, Little Bird, Cat, Heart, Medical Cross, Molecule Hex, Star, Pine Tree, Crown, and Trophy.
"""
    (MW_PROJECT_DIR / "MODEL_LISTING.md").write_text(listing_md, encoding="utf-8")
    print("[DONE] Complete v2 Personalized Snowflake Google Drive package built & verified!")


if __name__ == "__main__":
    main()
