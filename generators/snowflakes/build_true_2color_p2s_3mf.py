"""
Builds and verifies TRUE 2-Color Multi-Part Bambu Lab P2S .3MF plates where each ornament
is a single grouped object containing:
  - Part 1 (Extruder 1 — #FFFFFF Crisp White): Snowflake Body + 0.8mm Lit-Glow Floor (z = 0.0 .. 2.0 mm)
  - Part 2 (Extruder 2 — #C82333 Cranberry Red or #1D5FA7 Royal Ice Blue): Raised Name, Icon & Rim (z = 2.0 .. 2.6 mm)
So opening the .3MF in Bambu Studio IMMEDIATELY displays both colors with zero manual painting,
and prints with ONLY 1 single filament swap on the entire plate (at z = 2.00 mm)!
"""

import json
import shutil
import struct
import subprocess
import tempfile
import uuid
import zipfile
from pathlib import Path

OPENSCAD_BIN = r"C:\Tools\OpenSCAD-2026.11.29-x86-64\openscad.com"
BAMBU_BIN = r"C:\Program Files\Bambu Studio\bambu-studio.exe"

DRIVE_ROOT = Path(r"G:\My Drive\!cosplaydad3d")
LOCAL_SCAD = Path(__file__).resolve().parent / "cosplaydad_snowflake_studio.scad"
LOCAL_EXPORTS = DRIVE_ROOT / "06_Parametric_Suites" / "03_Filigree_Snowflake_Exports" / "sample_exports"
DRIVE_REPO_MIRROR = None  # Retired: repo on GitHub is Single Source of Truth
MW_PROJECT_DIR = DRIVE_ROOT / "04_MakerWorld_Models" / "MW_69_Parametric_Filigree_Snowflake_Generator"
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
    escaped = val.replace("\\", "\\\\").replace('"', '\\"')
    return f'"{escaped}"'


def export_part_binstl(out_stl: Path, part_mode: str, kv_overrides: dict[str, str]) -> None:
    merged = {
        "cli_preview": "true",
        "color_mode": scad_str("two_color_ams"),
        "export_part": scad_str(part_mode),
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
        raise RuntimeError(f"OpenSCAD failed ({part_mode}):\n{res.stderr}")


def binstl_to_indexed_mesh(stl_path: Path):
    """Deduplicates binary STL vertices into (vertices_list, triangles_list, bbox)."""
    with open(stl_path, "rb") as f:
        f.read(80)
        ntri = struct.unpack("<I", f.read(4))[0]
        raw = f.read()

    vert_map = {}
    verts = []
    tris = []
    xs, ys, zs = [], [], []

    for i in range(0, ntri * 50, 50):
        vals = struct.unpack("<12fH", raw[i : i + 50])
        idxs = []
        for j in (3, 6, 9):
            vx, vy, vz = round(vals[j], 4), round(vals[j + 1], 4), round(vals[j + 2], 4)
            key = (vx, vy, vz)
            vid = vert_map.get(key)
            if vid is None:
                vid = len(verts)
                vert_map[key] = vid
                verts.append(key)
                xs.append(vx)
                ys.append(vy)
                zs.append(vz)
            idxs.append(vid)
        if idxs[0] != idxs[1] and idxs[1] != idxs[2] and idxs[0] != idxs[2]:
            tris.append((idxs[0], idxs[1], idxs[2]))

    bbox = (min(xs), max(xs), min(ys), max(ys), min(zs), max(zs))
    return verts, tris, bbox


def build_multipart_2color_p2s_3mf(
    out_3mf: Path,
    ornament_specs: list[tuple[str, dict[str, str], tuple[float, float]]],
    slot1_hex: str,
    slot2_hex: str,
    plate_title: str,
) -> None:
    """
    Constructs a native Bambu Studio 02.08 multi-part 2-extruder .3MF (matching Gators_Emblem_Pendant_Profile.3mf),
    then passes it through Bambu Studio CLI to generate official thumbnails & verify 100% compatibility!
    """
    with zipfile.ZipFile(REF_P2S_3MF, "r") as zref:
        p2s_cfg = json.loads(zref.read("Metadata/project_settings.config").decode("utf-8"))

    # Preserve ALL per-filament array lengths from Gators' 2-filament P2S config so Bambu CLI validates 100%!
    p2s_cfg["printer_model"] = "Bambu Lab P2S"
    p2s_cfg["printer_settings_id"] = "Bambu Lab P2S 0.4 nozzle"
    p2s_cfg["print_settings_id"] = "0.20mm Standard @BBL P2S"
    p2s_cfg["curr_bed_type"] = "Textured PEI Plate"
    p2s_cfg["layer_height"] = "0.2"
    p2s_cfg["initial_layer_print_height"] = "0.2"
    p2s_cfg["wall_generator"] = "arachne"
    p2s_cfg["brim_type"] = "no_brim"
    p2s_cfg["enable_support"] = "0"
    p2s_cfg["enable_prime_tower"] = "1"
    p2s_cfg["top_shell_layers"] = "6"
    p2s_cfg["bottom_shell_layers"] = "6"
    p2s_cfg["filament_colour"][0] = slot1_hex
    p2s_cfg["filament_colour"][1] = slot2_hex

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        stage_3mf = tmp / "stage_2color.3mf"

        obj_files_bytes = {}
        rels_sub_lines = []
        root_resources_lines = []
        root_build_lines = []
        ms_object_lines = []
        ms_instance_lines = []
        ms_assemble_lines = []

        for k_idx, (orn_label, overrides, (dx, dy)) in enumerate(ornament_specs, start=1):
            base_stl = tmp / f"part_{k_idx}_base.stl"
            acc_stl = tmp / f"part_{k_idx}_acc.stl"
            export_part_binstl(base_stl, "base_only", overrides)
            export_part_binstl(acc_stl, "accent_only", overrides)

            v_base, t_base, bb_base = binstl_to_indexed_mesh(base_stl)
            v_acc, t_acc, bb_acc = binstl_to_indexed_mesh(acc_stl)

            # Center ornament horizontally/vertically around its combined XY center, keep Z exact (0..2.0 and 2.0..2.6)!
            cx_local = 0.5 * (bb_base[0] + bb_base[1])
            cy_local = 0.5 * (bb_base[2] + bb_base[3])

            sub_path = f"3D/Objects/object_{k_idx}.model"
            rels_sub_lines.append(
                f' <Relationship Target="/{sub_path}" Id="rel-{k_idx}" '
                'Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>'
            )

            base_id = 3 * k_idx - 2
            acc_id = 3 * k_idx - 1
            top_oid = 3 * k_idx

            # Build 3D/Objects/object_{k_idx}.model with globally unique sub-object IDs (`base_id` & `acc_id`)!
            sub_lines = [
                '<?xml version="1.0" encoding="UTF-8"?>',
                '<model unit="millimeter" xml:lang="en-US" '
                'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" '
                'xmlns:BambuStudio="http://schemas.bambulab.com/package/2021" '
                'xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06" '
                'requiredextensions="p">',
                ' <metadata name="BambuStudio:3mfVersion">1</metadata>',
                " <resources>",
                f'  <object id="{base_id}" p:UUID="{uuid.uuid4()}" type="model">',
                "   <mesh>",
                "    <vertices>",
            ]
            for vx, vy, vz in v_base:
                sub_lines.append(f'     <vertex x="{vx - cx_local:.4f}" y="{vy - cy_local:.4f}" z="{vz:.4f}"/>')
            sub_lines.append("    </vertices>")
            sub_lines.append("    <triangles>")
            for i1, i2, i3 in t_base:
                sub_lines.append(f'     <triangle v1="{i1}" v2="{i2}" v3="{i3}"/>')
            sub_lines.extend([
                "    </triangles>",
                "   </mesh>",
                "  </object>",
                f'  <object id="{acc_id}" p:UUID="{uuid.uuid4()}" type="model">',
                "   <mesh>",
                "    <vertices>",
            ])
            for vx, vy, vz in v_acc:
                sub_lines.append(f'     <vertex x="{vx - cx_local:.4f}" y="{vy - cy_local:.4f}" z="{vz:.4f}"/>')
            sub_lines.append("    </vertices>")
            sub_lines.append("    <triangles>")
            for i1, i2, i3 in t_acc:
                sub_lines.append(f'     <triangle v1="{i1}" v2="{i2}" v3="{i3}"/>')
            sub_lines.extend([
                "    </triangles>",
                "   </mesh>",
                "  </object>",
                " </resources>",
                "</model>",
            ])
            obj_files_bytes[sub_path] = "\n".join(sub_lines).encode("utf-8")

            px = 128.0 + dx
            py = 128.0 + dy
            total_faces = len(t_base) + len(t_acc)

            root_resources_lines.extend([
                f'  <object id="{top_oid}" p:UUID="{uuid.uuid4()}" type="model">',
                "   <components>",
                f'    <component p:path="/{sub_path}" objectid="{base_id}" p:UUID="{uuid.uuid4()}" transform="1 0 0 0 1 0 0 0 1 0 0 0"/>',
                f'    <component p:path="/{sub_path}" objectid="{acc_id}" p:UUID="{uuid.uuid4()}" transform="1 0 0 0 1 0 0 0 1 0 0 0"/>',
                "   </components>",
                "  </object>",
            ])
            root_build_lines.append(
                f'  <item objectid="{top_oid}" p:UUID="{uuid.uuid4()}" transform="1 0 0 0 1 0 0 0 1 {px:.4f} {py:.4f} 0" printable="1"/>'
            )

            ms_object_lines.extend([
                f'  <object id="{top_oid}">',
                f'    <metadata key="name" value="{orn_label}"/>',
                '    <metadata key="extruder" value="1"/>',
                f'    <metadata face_count="{total_faces}"/>',
                f'    <part id="{base_id}" subtype="normal_part" uuid="{uuid.uuid4()}">',
                f'      <metadata key="name" value="1_{orn_label}_Snowflake_White"/>',
                '      <metadata key="matrix" value="1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1"/>',
                f'      <metadata key="source_file" value="{out_3mf.name}"/>',
                f'      <metadata key="source_object_id" value="{k_idx - 1}"/>',
                '      <metadata key="source_volume_id" value="0"/>',
                '      <metadata key="source_offset_x" value="0"/>',
                '      <metadata key="source_offset_y" value="0"/>',
                '      <metadata key="source_offset_z" value="0"/>',
                '      <metadata key="extruder" value="1"/>',
                f'      <mesh_stat face_count="{len(t_base)}" edges_fixed="0" degenerate_facets="0" facets_removed="0" facets_reversed="0" backwards_edges="0"/>',
                "    </part>",
                f'    <part id="{acc_id}" subtype="normal_part" uuid="{uuid.uuid4()}">',
                f'      <metadata key="name" value="2_{orn_label}_Name_Accent"/>',
                '      <metadata key="matrix" value="1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1"/>',
                f'      <metadata key="source_file" value="{out_3mf.name}"/>',
                f'      <metadata key="source_object_id" value="{k_idx - 1}"/>',
                '      <metadata key="source_volume_id" value="1"/>',
                '      <metadata key="source_offset_x" value="0"/>',
                '      <metadata key="source_offset_y" value="0"/>',
                '      <metadata key="source_offset_z" value="0"/>',
                '      <metadata key="extruder" value="2"/>',
                f'      <mesh_stat face_count="{len(t_acc)}" edges_fixed="0" degenerate_facets="0" facets_removed="0" facets_reversed="0" backwards_edges="0"/>',
                "    </part>",
                "  </object>",
            ])
            ms_instance_lines.extend([
                "    <model_instance>",
                f'      <metadata key="object_id" value="{top_oid}"/>',
                '      <metadata key="instance_id" value="0"/>',
                f'      <metadata key="identify_id" value="{100 + k_idx * 10}"/>',
                "    </model_instance>",
            ])
            ms_assemble_lines.extend([
                f'   <assemble_item object_id="{top_oid}" instance_id="0" transform="1 0 0 0 1 0 0 0 1 {dx:.4f} {dy:.4f} 0" offset="0 0 0" />',
                f'   <assemble_item object_id="{top_oid}" volume_id="0" transform="1 0 0 0 1 0 0 0 1 0 0 0" />',
                f'   <assemble_item object_id="{top_oid}" volume_id="1" transform="1 0 0 0 1 0 0 0 1 0 0 0" />',
            ])

        content_types_xml = (
            '<?xml version="1.0" encoding="UTF-8"?>\n'
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">\n'
            ' <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>\n'
            ' <Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>\n'
            ' <Default Extension="png" ContentType="image/png"/>\n'
            ' <Default Extension="gcode" ContentType="text/x.gcode"/>\n'
            "</Types>"
        )
        root_rels_xml = (
            '<?xml version="1.0" encoding="UTF-8"?>\n'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n'
            ' <Relationship Target="/3D/3dmodel.model" Id="rel-1" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>\n'
            "</Relationships>"
        )
        model_rels_xml = (
            '<?xml version="1.0" encoding="UTF-8"?>\n'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n'
            + "\n".join(rels_sub_lines)
            + "\n</Relationships>"
        )
        root_model_xml = "\n".join([
            '<?xml version="1.0" encoding="UTF-8"?>',
            '<model unit="millimeter" xml:lang="en-US" '
            'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" '
            'xmlns:BambuStudio="http://schemas.bambulab.com/package/2021" '
            'xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06" '
            'requiredextensions="p">',
            ' <metadata name="Application">BambuStudio-02.08.02.61</metadata>',
            ' <metadata name="BambuStudio:3mfVersion">1</metadata>',
            ' <metadata name="Designer">@CosplayDad3D</metadata>',
            f' <metadata name="Title">{plate_title}</metadata>',
            " <resources>",
            *root_resources_lines,
            " </resources>",
            f' <build p:UUID="{uuid.uuid4()}">',
            *root_build_lines,
            " </build>",
            "</model>",
        ])
        model_settings_xml = "\n".join([
            '<?xml version="1.0" encoding="UTF-8"?>',
            "<config>",
            *ms_object_lines,
            "  <plate>",
            '    <metadata key="plater_id" value="1"/>',
            f'    <metadata key="plater_name" value="{plate_title}"/>',
            '    <metadata key="locked" value="false"/>',
            '    <metadata key="filament_map_mode" value="Auto For Flush"/>',
            '    <metadata key="filament_maps" value="1 1"/>',
            '    <metadata key="filament_volume_maps" value="0 0"/>',
            *ms_instance_lines,
            "  </plate>",
            "  <assemble>",
            *ms_assemble_lines,
            "  </assemble>",
            "</config>",
        ])
        slice_info_xml = (
            '<?xml version="1.0" encoding="UTF-8"?>\n'
            "<config>\n"
            "  <header>\n"
            '    <header_item key="X-BBL-Client-Type" value="slicer"/>\n'
            '    <header_item key="X-BBL-Client-Version" value="02.08.02.61"/>\n'
            "  </header>\n"
            "</config>\n"
        )

        cut_info_xml = (
            '<?xml version="1.0" encoding="UTF-8"?>\n'
            "<objects>\n"
            + "\n".join([
                f' <object id="{3 * k}">\n  <cut_id id="0" check_sum="1" connectors_cnt="0"/>\n </object>'
                for k in range(1, len(ornament_specs) + 1)
            ])
            + "\n</objects>\n"
        )
        fil_seq_json = '{"plate_1":{"nozzle_sequence":[],"optimal_assignment":[],"sequence":[]}}'

        with zipfile.ZipFile(stage_3mf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            zf.writestr("[Content_Types].xml", content_types_xml.encode("utf-8"))
            zf.writestr("_rels/.rels", root_rels_xml.encode("utf-8"))
            zf.writestr("3D/_rels/3dmodel.model.rels", model_rels_xml.encode("utf-8"))
            zf.writestr("3D/3dmodel.model", root_model_xml.encode("utf-8"))
            for spath, sbytes in obj_files_bytes.items():
                zf.writestr(spath, sbytes)
            zf.writestr("Metadata/model_settings.config", model_settings_xml.encode("utf-8"))
            zf.writestr("Metadata/project_settings.config", json.dumps(p2s_cfg, indent=4).encode("utf-8"))
            zf.writestr("Metadata/slice_info.config", slice_info_xml.encode("utf-8"))
            zf.writestr("Metadata/cut_information.xml", cut_info_xml.encode("utf-8"))
            zf.writestr("Metadata/filament_sequence.json", fil_seq_json.encode("utf-8"))

        # Pass stage_3mf through Bambu Studio CLI itself so Bambu Studio validates all parts/extruders
        # AND renders official 2-color Metadata/plate_1.png + Metadata/top_1.png thumbnails!
        bambu_verified_3mf = tmp / "bambu_verified.3mf"
        res = subprocess.run(
            [BAMBU_BIN, "--debug", "4", "--export-3mf", str(bambu_verified_3mf), str(stage_3mf)],
            capture_output=True,
            text=True,
        )
        if res.returncode != 0:
            raise RuntimeError(f"Bambu CLI rc={res.returncode}\nSTDOUT:\n{res.stdout[-1500:]}\nSTDERR:\n{res.stderr[-1500:]}")

        # Re-inject our full P2S project_settings.config (in case CLI trimmed user preset names) while keeping Bambu's thumbnails!
        if out_3mf.exists():
            out_3mf.unlink()
        with zipfile.ZipFile(bambu_verified_3mf, "r") as zin, zipfile.ZipFile(
            out_3mf, "w", compression=zipfile.ZIP_DEFLATED
        ) as zout:
            for info in zin.infolist():
                if info.filename == "Metadata/project_settings.config":
                    continue
                zout.writestr(info, zin.read(info.filename))
            zout.writestr("Metadata/project_settings.config", json.dumps(p2s_cfg, indent=4).encode("utf-8"))


def main():
    # Sync updated .scad to Google Drive!
    shutil.copy2(LOCAL_SCAD, MW_PROJECT_DIR / "cosplaydad_snowflake_studio.scad")
    if DRIVE_REPO_MIRROR:
        DRIVE_REPO_MIRROR.mkdir(parents=True, exist_ok=True)
        shutil.copy2(LOCAL_SCAD, DRIVE_REPO_MIRROR / "cosplaydad_snowflake_studio.scad")
    print("[OK] Synced updated top-level 2-color cosplaydad_snowflake_studio.scad to Google Drive!")

    # Remove old single-color 03_Family_Names_Optional_2Color_AMS_Bambu_P2S.3mf if name changed or overwrite it directly!
    out_fam_2c = PROFILE_3MF_DIR / "03_Family_Names_Optional_2Color_AMS_Bambu_P2S.3mf"
    family_5_specs = [
        (
            "Mia_Star",
            {"Name_1": scad_str("Mia"), "Badge_Icon": scad_str("star"), "size_preset": scad_str("tree_88"), "single_index_override": "1"},
            (-80.0, +54.0),
        ),
        (
            "Maggie_Crown",
            {"Name_1": scad_str("Maggie"), "Badge_Icon": scad_str("crown"), "size_preset": scad_str("tree_88"), "single_index_override": "2"},
            (0.0, +54.0),
        ),
        (
            "Kevin",
            {"Name_1": scad_str("Kevin"), "Badge_Icon": scad_str("none"), "size_preset": scad_str("tree_88"), "single_index_override": "3"},
            (+80.0, +54.0),
        ),
        (
            "Heather_Heart",
            {"Name_1": scad_str("Heather"), "Badge_Icon": scad_str("heart"), "size_preset": scad_str("tree_88"), "single_index_override": "4"},
            (-52.0, -54.0),
        ),
        (
            "The_Millers_2026",
            {
                "Name_1": scad_str("The Miller's"),
                "Line_2_Text": scad_str("2026"),
                "Badge_Icon": scad_str("tree"),
                "plaque_shape": scad_str("scroll_ribbon"),
                "size_preset": scad_str("large_105"),
                "single_index_override": "8",
            },
            (+48.0, -54.0),
        ),
    ]

    build_multipart_2color_p2s_3mf(
        out_3mf=out_fam_2c,
        ornament_specs=family_5_specs,
        slot1_hex="#FFFFFF",
        slot2_hex="#C82333",
        plate_title="Family_Snowflakes_2Color_White_And_Red_P2S",
    )
    shutil.copy2(out_fam_2c, LOCAL_EXPORTS / out_fam_2c.name)
    print(f"[OK] Built TRUE 2-Color Family P2S 3MF: {out_fam_2c} ({out_fam_2c.stat().st_size // 1024} KB)")

    # Also build a bonus 2-Color Pets & Workplace P2S 3MF (White + Royal Ice Blue)!
    out_pets_2c = PROFILE_3MF_DIR / "05_Pets_And_Workplace_Optional_2Color_AMS_Bambu_P2S.3mf"
    pets_5_specs = [
        (
            "Rover_Paw",
            {"Name_1": scad_str("Rover"), "Badge_Icon": scad_str("paw"), "size_preset": scad_str("tree_88"), "single_index_override": "0"},
            (-80.0, +54.0),
        ),
        (
            "Max_Bone",
            {"Name_1": scad_str("Max"), "Badge_Icon": scad_str("bone"), "size_preset": scad_str("tree_88"), "single_index_override": "5"},
            (0.0, +54.0),
        ),
        (
            "Tweety_Bird",
            {"Name_1": scad_str("Tweety"), "Badge_Icon": scad_str("bird"), "size_preset": scad_str("tree_88"), "single_index_override": "6"},
            (+80.0, +54.0),
        ),
        (
            "Gelest_2026",
            {"Name_1": scad_str("Gelest"), "Line_2_Text": scad_str("2026"), "Badge_Icon": scad_str("lab_hex"), "size_preset": scad_str("large_105"), "single_index_override": "2"},
            (-52.0, -54.0),
        ),
        (
            "York_Hospital_2026",
            {"Name_1": scad_str("York Hospital"), "Line_2_Text": scad_str("2026"), "Badge_Icon": scad_str("medical"), "size_preset": scad_str("large_105"), "single_index_override": "4"},
            (+52.0, -54.0),
        ),
    ]

    build_multipart_2color_p2s_3mf(
        out_3mf=out_pets_2c,
        ornament_specs=pets_5_specs,
        slot1_hex="#FFFFFF",
        slot2_hex="#1D5FA7",
        plate_title="Pets_Workplace_Snowflakes_2Color_White_And_Blue_P2S",
    )
    shutil.copy2(out_pets_2c, LOCAL_EXPORTS / out_pets_2c.name)
    print(f"[OK] Built TRUE 2-Color Pets/Workplace P2S 3MF: {out_pets_2c} ({out_pets_2c.stat().st_size // 1024} KB)")

    # Extract Bambu Studio's OWN native rendered thumbnails (`Metadata/top_1.png` & `Metadata/plate_1.png`) to verify!
    for label, p3mf in [("family_2c", out_fam_2c), ("pets_2c", out_pets_2c)]:
        with zipfile.ZipFile(p3mf, "r") as z:
            ms_txt = z.read("Metadata/model_settings.config").decode("utf-8")
            ext2_cnt = ms_txt.count('<metadata key="extruder" value="2"/>')
            print(f"  [{label}] Bambu model_settings extruder=2 part count: {ext2_cnt} (expected 5)")
            assert ext2_cnt == 5, f"Expected 5 extruder=2 parts, got {ext2_cnt}!\n{ms_txt[:800]}"
            (GALLERY_DIR / f"03_BambuStudio_Native_Render_{label}_plate.png").write_bytes(z.read("Metadata/plate_1.png"))
            (GALLERY_DIR / f"03_BambuStudio_Native_Render_{label}_top.png").write_bytes(z.read("Metadata/top_1.png"))
    print("[DONE] Bambu Studio natively rendered both 2-Color .3MF plates!")


if __name__ == "__main__":
    main()
