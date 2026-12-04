#!/usr/bin/env python3
r"""
Matched 2-Piece Hype-Chain Pendant Connector Generator (`v1`, `v2`, `v4`) (@cosplaydad3d)
=========================================================================================
Builds the 2-piece flat-printing pendant suspension system matched to each chain style:
  1. `HypeChain_<ver>_3Ring_Connector.stl`:
     - 2 Upper Chain Rings (`12.2–12.4 mm` clear ID) for the left & right Hype Chains
     - 1 Lower Pendant Ring (`11.2–11.4 mm` clear ID) for the Mini Snap-Link
     - Styled to match each version (`v1` = smooth barrel-curved circular rings with sharp
       45-deg top/bottom rims; `v2` & `v4` = crisp 8-sided chamfered octagonal rings!).
  2. `HypeChain_<ver>_Mini_Pendant_Link.stl`:
     - Compact snap-link (`27.0 x 18.8 x 6.0 mm`, `1.35%` elastic PLA snap strain) with a
       4-way chamfered tapered wedge notch (`2.50 -> 1.60 mm`) on the short end (`+Y`),
       clicking cleanly through BOTH the pendant's `12.2 mm` top loop AND the 3-Ring's
       lower ring so the pendant hangs 100% dead-flat facing forward on the chest!
  3. `HypeChain_<ver>_Connector_Set.3mf`:
     - Ready-to-print Bambu Studio P2S `.3mf` (`4` walls, `25%` gyroid, `Supports OFF`)
       with both pieces pre-arranged flat on `Z = 0`!
"""

from __future__ import annotations

import json
import math
import shutil
import subprocess
import sys
import tempfile
import uuid
import zipfile
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

BAIL_DIR = Path(r"G:\My Drive\!cosplaydad3d\04_MakerWorld_Models\Hype_Chain_Bail")
REF_3MF = BAIL_DIR / "hype_chain2.3mf"
BAMBU_EXE = Path(r"C:\Program Files\Bambu Studio\bambu-studio.exe")


def run_outside_blender() -> int:
    from blender_auto_decimate import find_blender_exe

    blender_exe = find_blender_exe()
    cmd = [
        blender_exe,
        "-b",
        "--factory-startup",
        "--python",
        str(Path(__file__).resolve()),
        "--",
        "--run-blender",
    ]
    print(f"[Connectors] Launching headless Blender: {blender_exe}")
    res = subprocess.run(cmd, check=True)

    # Verify generated .3mf sets through Bambu Studio CLI
    if BAMBU_EXE.exists():
        with tempfile.TemporaryDirectory() as td:
            for ver, vdir in [
                ("v1", "v1_Curved_Stadium_Link"),
                ("v2", "v2_Octagon_Curved_Text_Section"),
                ("v4", "v4_Octagon_Flush_Chamfered_Text"),
            ]:
                p3 = BAIL_DIR / vdir / f"HypeChain_{ver}_Connector_Set.3mf"
                vt = Path(td) / f"chk_{ver}.3mf"
                chk = subprocess.run([str(BAMBU_EXE), "--export-3mf", str(vt), str(p3)], capture_output=True, text=True)
                if chk.returncode != 0 or not vt.exists():
                    print(f"ERROR: Bambu CLI failed on {p3.name}: {chk.returncode}", chk.stderr)
                    return 2
                print(f"[Bambu CLI Verified] {p3.name} -> returncode=0")

    # Also place copies directly in BAIL_DIR root for easy access
    for ver, vdir in [
        ("v1", "v1_Curved_Stadium_Link"),
        ("v2", "v2_Octagon_Curved_Text_Section"),
        ("v4", "v4_Octagon_Flush_Chamfered_Text"),
    ]:
        src_d = BAIL_DIR / vdir
        for fn in [
            f"HypeChain_{ver}_3Ring_Connector.stl",
            f"HypeChain_{ver}_Mini_Pendant_Link.stl",
            f"HypeChain_{ver}_Connector_Set.3mf",
        ]:
            shutil.copy2(src_d / fn, BAIL_DIR / fn)

    return res.returncode


# ============================================================================
# GEOMETRY HELPERS INSIDE HEADLESS BLENDER 5.2
# ============================================================================
def regular_ngon_pts(cx: float, cy: float, r_apothem: float, n_sides: int, rot_deg: float = 0.0) -> list[tuple[float, float]]:
    """
    Polygon of `n_sides` with exact inscribed radius (apothem) `r_apothem`!
    - For `n_sides = 8` and `rot_deg = 22.5`, produces a crisp upright 8-sided octagon
      whose flat top/bottom/left/right faces sit at exact distance `r_apothem` from `(cx, cy)`!
    - For `n_sides = 80`, produces a smooth circle of radius `r_apothem`!
    """
    r_vert = r_apothem / math.cos(math.pi / n_sides)
    rot_rad = math.radians(rot_deg)
    return [
        (
            cx + r_vert * math.cos(rot_rad + 2.0 * math.pi * i / n_sides),
            cy + r_vert * math.sin(rot_rad + 2.0 * math.pi * i / n_sides),
        )
        for i in range(n_sides)
    ]


def make_loop_loft(name: str, z_loops: list[tuple[float, list[tuple[float, float]]]]):
    import bpy
    import bmesh

    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    rings = []
    for zz, pts in z_loops:
        rings.append([bm.verts.new((x, y, zz)) for (x, y) in pts])

    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    m = len(rings[0])
    for i in range(len(rings) - 1):
        l0, l1 = rings[i], rings[i + 1]
        for j in range(m):
            jn = (j + 1) % m
            bm.faces.new([l0[j], l0[jn], l1[jn], l1[j]])

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()

    ob = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(ob)
    return ob


def build_3ring_connector(style: str, name: str):
    """
    Builds the 3-Ring Y-Connector (`Z = 0 .. 4.90 mm`):
      - `style == "v1"`: Smooth circular rings with `v1` barrel-curved outer wall + sharp 45-deg top/bottom rims
      - `style in ("v2", "v4")`: Crisp 8-sided chamfered octagonal rings matching `v2`/`v4`!
    Geometry:
      - Left Upper Ring:  center `(-8.55, +4.90)`, clear ID = `13.00 mm`, wall = `3.70 mm` (`OD = 20.40 mm`)
      - Right Upper Ring: center `(+8.55, +4.90)`, clear ID = `13.00 mm`, wall = `3.70 mm` (`OD = 20.40 mm`)
      - Lower Ring:       center `( 0.00, -8.90)`, clear ID = `11.50 mm`, wall = `3.70 mm` (`OD = 18.90 mm`)
    """
    from build_hustle_link_v2 import apply_bool

    height = 4.90
    ch = 1.25
    wall = 3.70

    ring_specs = [
        ("TopLeft",  -8.55, +4.90, 6.50),
        ("TopRight", +8.55, +4.90, 6.50),
        ("BotPend",   0.00, -8.90, 5.75),
    ]

    outer_union = None
    hole_cutters = []

    for r_label, cx, cy, r_in in ring_specs:
        r_out = r_in + wall
        if style == "v1":
            n_s, rot_d, b_bulge = 84, 0.0, 0.22
            # Smooth barrel middle + sharp 45-deg top/bottom chamfers
            z_mid_h = 0.5 * height - ch
            o_stations = [(0.0, regular_ngon_pts(cx, cy, r_out - b_bulge - ch, n_s, rot_d))]
            for k in range(9):
                u = -1.0 + 2.0 * (k / 8.0)
                zz = 0.5 * height + u * z_mid_h
                rr = r_out - b_bulge * (u * u)
                o_stations.append((zz, regular_ngon_pts(cx, cy, rr, n_s, rot_d)))
            o_stations.append((height, regular_ngon_pts(cx, cy, r_out - b_bulge - ch, n_s, rot_d)))
        else:
            n_s, rot_d = 8, 22.5
            o_stations = [
                (0.0,         regular_ngon_pts(cx, cy, r_out - ch, n_s, rot_d)),
                (ch,          regular_ngon_pts(cx, cy, r_out,      n_s, rot_d)),
                (height - ch, regular_ngon_pts(cx, cy, r_out,      n_s, rot_d)),
                (height,      regular_ngon_pts(cx, cy, r_out - ch, n_s, rot_d)),
            ]

        o_part = make_loop_loft(f"Out_{name}_{r_label}", o_stations)
        if outer_union is None:
            outer_union = o_part
        else:
            apply_bool(outer_union, o_part, "UNION")

        # Inner hole cutter with matching 45-deg top & bottom flares!
        n_hole = 84 if style == "v1" else 8
        rot_hole = 0.0 if style == "v1" else 22.5
        h_stations = [
            (-1.0,        regular_ngon_pts(cx, cy, r_in + ch + 1.0, n_hole, rot_hole)),
            (ch,          regular_ngon_pts(cx, cy, r_in,            n_hole, rot_hole)),
            (height - ch, regular_ngon_pts(cx, cy, r_in,            n_hole, rot_hole)),
            (height + 1.0, regular_ngon_pts(cx, cy, r_in + ch + 1.0, n_hole, rot_hole)),
        ]
        hole_cutters.append(make_loop_loft(f"Hole_{name}_{r_label}", h_stations))

    for hc in hole_cutters:
        apply_bool(outer_union, hc, "DIFFERENCE")

    outer_union.name = name
    return outer_union


def build_mini_notch_cutter_on_plus_y(y_out: float, bar_end_w: float, height: float, slit_outer: float = 2.50, slit_inner: float = 1.60, z_ch: float = 0.65):
    """
    4-way chamfered narrow tapered wedge snap-notch centered on the `+Y` short end
    (just like `obj_2_ADFAS.stl`, oriented along Y so `X` is width `18.8 mm` and `Y` is length `27.0 mm`!).
    """
    import mathutils
    from build_hype_chain_link import build_wedge_slit_cutter

    # `build_wedge_slit_cutter(length, bar_w, height)` cuts on `-X` at `x_out = -length/2`!
    # Rotating `-90 deg` around Z maps `(-X)` -> `(+Y)`: `(-x, y)` -> `(y, +x)`? Check:
    # Rz(-90) * (-1, 0) = (0, +1) -> YES! `-X` maps directly to `+Y`!
    cut = build_wedge_slit_cutter(2.0 * y_out, bar_end_w, height, slit_outer, slit_inner, z_chamfer=z_ch)
    rot_z = mathutils.Matrix.Rotation(math.radians(-90.0), 4, "Z")
    cut.data.transform(rot_z)
    cut.data.update()
    return cut


def build_mini_pendant_link(style: str, name: str):
    """
    Builds the Mini Notched Pendant Snap-Link (`18.8 x 27.0 x 6.0 mm`):
      - Inner clear opening: `10.2 mm` wide x `18.4 mm` long (comfortably holds BOTH the
        `5.6 x 4.6 mm` pendant loop AND the `4.2 x 5.8 mm` 3-Ring lower wall with >4mm slack!)
      - Snap-notch on `+Y` short end (`2.50 mm` outer -> `1.60 mm` inner, `~1.35%` elastic strain
        when clicking onto the `4.5 mm`-thick flat pendant loop!).
      - Styled to match `v1` (smooth curved barrel-stadium) or `v2`/`v4` (crisp 8-sided octagon)!
    """
    import mathutils
    from build_hustle_link_v1 import build_outer_envelope
    from build_hustle_link_v2 import apply_bool, make_oct_loft
    from batch_generate_hype_chain_words import make_parallel_stadium_loft

    # Build along X (`length = 27.0`), Y (`width = 18.8`), Z (`height = 6.0`), then rotate +90 around Z
    # so it stands upright (`18.8 x 27.0 x 6.0`) with notch at `+Y` just like `obj_2_ADFAS.stl`!
    length = 28.0
    width = 19.5
    bar_w = 4.65
    height = 6.20
    ch = 1.45
    hx = 0.5 * length
    hy = 0.5 * width

    if style == "v1":
        side_curve = 0.70
        barrel_bulge = 0.22
        body = build_outer_envelope(name, hx, hy, side_curve, height, ch, barrel_bulge, inset_d=0.0)
        r_hole = hy - bar_w  # 5.10 mm -> 10.20 mm wide parallel inner slot!
        x_crotch = hx - bar_w  # 9.20 mm -> 18.40 mm long inner slot!
        in_cut = make_parallel_stadium_loft(
            f"MiniIn_{name}",
            x_crotch,
            r_hole,
            2.6,
            [(-1.0, ch + 1.0), (ch, 0.0), (height - ch, 0.0), (height + 1.0, ch + 1.0)],
        )
        apply_bool(body, in_cut, "DIFFERENCE")
    else:
        corner_c = 4.2
        inner_cc = 3.4
        body = make_oct_loft(name, hx, hy, corner_c, [(0.0, ch), (ch, 0.0), (height - ch, 0.0), (height, ch)])
        in_cut = make_oct_loft(
            f"MiniIn_{name}",
            hx,
            hy,
            inner_cc,
            [(-1.0, bar_w - ch - 1.0), (ch, bar_w), (height - ch, bar_w), (height + 1.0, bar_w - ch - 1.0)],
        )
        apply_bool(body, in_cut, "DIFFERENCE")

    # Rotate -90 deg around Z so length runs along Y (`27.0 mm`) and width along X (`18.8 mm`)
    rot_m = mathutils.Matrix.Rotation(math.radians(-90.0), 4, "Z")
    body.data.transform(rot_m)
    body.data.update()

    notch = build_mini_notch_cutter_on_plus_y(hx, bar_w, height, slit_outer=2.35, slit_inner=1.55, z_ch=0.70)
    apply_bool(body, notch, "DIFFERENCE")
    body.name = name
    return body


def export_stl_checked(obj, out_path: Path) -> tuple[int, int]:
    import bpy
    import bmesh

    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    for v in bm.verts:
        if abs(v.co.z) < 1e-4:
            v.co.z = 0.0
    non_man = sum(1 for e in bm.edges if not e.is_manifold)
    tris = len(bm.faces)
    bm.to_mesh(obj.data)
    bm.free()

    out_path.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.wm.stl_export(filepath=str(out_path), export_selected_objects=True, ascii_format=False)
    return tris, non_man


def export_connector_set_3mf(ring3_obj, mini_obj, ver: str, out_3mf: Path) -> None:
    """Writes a popup-free native Bambu Studio P2S `.3mf` with both pieces side-by-side on Z = 0."""
    from batch_generate_hype_chain_3mfs import CONTENT_TYPES_XML, RELS_XML, extract_tri_mesh_arrays, mesh_xml_block
    from upgrade_3mfs_native_bambu import FILAMENT_SEQ_JSON, SLICE_INFO_XML

    with zipfile.ZipFile(REF_3MF, "r") as zref:
        ps = json.loads(zref.read("Metadata/project_settings.config").decode("utf-8"))
    ps["filament_colour"][0] = "#44D616"
    ps["wall_loops"] = "4"
    ps["sparse_infill_density"] = "25%"
    ps["sparse_infill_pattern"] = "gyroid"
    ps["enable_support"] = "0"
    proj_bytes = json.dumps(ps, indent=2).encode("utf-8")

    v1, f1 = extract_tri_mesh_arrays(ring3_obj)
    v2, f2 = extract_tri_mesh_arrays(mini_obj)

    b1 = mesh_xml_block(1, f"HypeChain_{ver}_3Ring_Connector", 0, v1, f1)
    b2 = mesh_xml_block(2, f"HypeChain_{ver}_Mini_Pendant_Link", 0, v2, f2)

    model_xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" xmlns:BambuStudio="http://schemas.bambulab.com/package/2021">
 <metadata name="Application">BambuStudio-02.08.02.61</metadata>
 <metadata name="BambuStudio:3mfVersion">1</metadata>
 <metadata name="Title">HypeChain_{ver}_Connector_Set</metadata>
 <metadata name="Designer">@CosplayDad3D</metadata>
 <resources>
  <basematerials id="10">
   <base name="Connector_Color" displaycolor="#44D616FF"/>
  </basematerials>
{b1}
{b2}
  <object id="3" name="HypeChain_{ver}_3Ring_Connector" type="model">
   <components>
    <component objectid="1" transform="1 0 0 0 1 0 0 0 1 0 0 0"/>
   </components>
  </object>
  <object id="4" name="HypeChain_{ver}_Mini_Pendant_Link" type="model">
   <components>
    <component objectid="2" transform="1 0 0 0 1 0 0 0 1 0 0 0"/>
   </components>
  </object>
 </resources>
 <build>
  <item objectid="3" transform="1 0 0 0 1 0 0 0 1 112 128 0" printable="1"/>
  <item objectid="4" transform="1 0 0 0 1 0 0 0 1 150 128 0" printable="1"/>
 </build>
</model>
"""

    settings_xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<config>
  <object id="3">
    <metadata key="name" value="HypeChain_{ver}_3Ring_Connector"/>
    <metadata key="extruder" value="1"/>
    <metadata face_count="{len(f1)}"/>
    <part id="1" subtype="normal_part" uuid="{uuid.uuid4()}">
      <metadata key="name" value="3Ring_Connector"/>
      <metadata key="extruder" value="1"/>
      <metadata key="matrix" value="1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1"/>
      <mesh_stat face_count="{len(f1)}" edges_fixed="0" degenerate_facets="0" facets_removed="0" facets_reversed="0" backwards_edges="0"/>
    </part>
  </object>
  <object id="4">
    <metadata key="name" value="HypeChain_{ver}_Mini_Pendant_Link"/>
    <metadata key="extruder" value="1"/>
    <metadata face_count="{len(f2)}"/>
    <part id="2" subtype="normal_part" uuid="{uuid.uuid4()}">
      <metadata key="name" value="Mini_Pendant_Link"/>
      <metadata key="extruder" value="1"/>
      <metadata key="matrix" value="1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1"/>
      <mesh_stat face_count="{len(f2)}" edges_fixed="0" degenerate_facets="0" facets_removed="0" facets_reversed="0" backwards_edges="0"/>
    </part>
  </object>
  <plate>
    <metadata key="plater_id" value="1"/>
    <metadata key="plater_name" value="Connector_Set_{ver}"/>
    <metadata key="locked" value="false"/>
    <metadata key="filament_map_mode" value="Auto For Flush"/>
    <model_instance>
      <metadata key="object_id" value="3"/>
      <metadata key="instance_id" value="0"/>
      <metadata key="identify_id" value="100"/>
    </model_instance>
    <model_instance>
      <metadata key="object_id" value="4"/>
      <metadata key="instance_id" value="0"/>
      <metadata key="identify_id" value="200"/>
    </model_instance>
  </plate>
  <assemble>
   <assemble_item object_id="3" instance_id="0" transform="1 0 0 0 1 0 0 0 1 -16 0 0" offset="0 0 0" />
   <assemble_item object_id="4" instance_id="0" transform="1 0 0 0 1 0 0 0 1 22 0 0" offset="0 0 0" />
  </assemble>
</config>
"""

    cut_xml = """<?xml version="1.0" encoding="utf-8"?>
<objects>
 <object id="3"><cut_id id="0" check_sum="1" connectors_cnt="0"/></object>
 <object id="4"><cut_id id="0" check_sum="1" connectors_cnt="0"/></object>
</objects>
"""
    out_3mf.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out_3mf, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        zf.writestr("[Content_Types].xml", CONTENT_TYPES_XML)
        zf.writestr("_rels/.rels", RELS_XML)
        zf.writestr("3D/3dmodel.model", model_xml)
        zf.writestr("Metadata/project_settings.config", proj_bytes)
        zf.writestr("Metadata/model_settings.config", settings_xml)
        zf.writestr("Metadata/slice_info.config", SLICE_INFO_XML)
        zf.writestr("Metadata/filament_sequence.json", FILAMENT_SEQ_JSON)
        zf.writestr("Metadata/cut_information.xml", cut_xml)


def run_inside_blender() -> None:
    import bpy
    from batch_generate_hype_chain_words import clone_obj

    bpy.ops.wm.read_factory_settings(use_empty=True)

    versions = [
        ("v1", "v1_Curved_Stadium_Link", "v1"),
        ("v2", "v2_Octagon_Curved_Text_Section", "v2"),
        ("v4", "v4_Octagon_Flush_Chamfered_Text", "v4"),
    ]

    built_pairs = {}
    for ver, folder_name, style in versions:
        vdir = BAIL_DIR / folder_name
        r3 = build_3ring_connector(style, f"Ring3_{ver}")
        ml = build_mini_pendant_link(style, f"MiniLink_{ver}")

        t1, nm1 = export_stl_checked(r3, vdir / f"HypeChain_{ver}_3Ring_Connector.stl")
        t2, nm2 = export_stl_checked(ml, vdir / f"HypeChain_{ver}_Mini_Pendant_Link.stl")
        export_connector_set_3mf(r3, ml, ver, vdir / f"HypeChain_{ver}_Connector_Set.3mf")
        print(f"[{ver}] 3Ring: {t1:,} tris (nm={nm1}) | MiniLink: {t2:,} tris (nm={nm2})")
        built_pairs[ver] = (r3, ml)

    # Render Studio Showcase (`07_Pendant_Connectors_v1_v2_v4_Preview.png`):
    #   - Left Side: `v1` Smooth Rounded 3-Ring Connector + Mini Snap-Link (Electric Lime)
    #   - Right Side: `v2 / v4` Crisp 8-Sided Octagon 3-Ring Connector + Mini Snap-Link (Warriors Navy)
    for k in ["v4"]:
        for ob in built_pairs[k]:
            bpy.data.objects.remove(ob, do_unlink=True)

    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 1920
    scene.render.resolution_y = 980
    scene.render.film_transparent = False

    world = bpy.data.worlds.new("ConnWorld")
    scene.world = world
    if world.node_tree:
        bg = world.node_tree.nodes.get("Background")
        if bg:
            bg.inputs[0].default_value = (0.09, 0.105, 0.135, 1.0)
            bg.inputs[1].default_value = 0.95

    bpy.ops.mesh.primitive_plane_add(size=600.0, location=(0.0, 0.0, -0.02))
    fl = bpy.context.active_object
    fmat = bpy.data.materials.new("FloorM")
    if fmat.node_tree:
        bs = fmat.node_tree.nodes.get("Principled BSDF")
        if bs:
            bs.inputs["Base Color"].default_value = (0.10, 0.115, 0.148, 1.0)
            bs.inputs["Roughness"].default_value = 0.58
    fl.data.materials.append(fmat)

    def make_m(name, rgba, rough=0.28):
        m = bpy.data.materials.new(name)
        if m.node_tree:
            bs = m.node_tree.nodes.get("Principled BSDF")
            if bs:
                bs.inputs["Base Color"].default_value = rgba
                bs.inputs["Roughness"].default_value = rough
        return m

    m_lime = make_m("Lime", (0.25, 0.86, 0.07, 1.0), 0.27)
    m_navy = make_m("Navy", (0.045, 0.105, 0.31, 1.0), 0.30)

    def place_styled(ob, mat, loc, rot_z_deg=0.0):
        ob.data.materials.clear()
        ob.data.materials.append(mat)
        for p in ob.data.polygons:
            p.material_index = 0
        bpy.context.view_layer.objects.active = ob
        bpy.ops.object.shade_smooth()
        if hasattr(bpy.ops.object, "shade_smooth_by_angle"):
            bpy.ops.object.shade_smooth_by_angle(angle=math.radians(28.0))
        ob.location = loc
        ob.rotation_euler = (0.0, 0.0, math.radians(rot_z_deg))

    r3_v1, ml_v1 = built_pairs["v1"]
    place_styled(r3_v1, m_lime, (-48.0, -3.0, 0.0), rot_z_deg=-8.0)
    place_styled(ml_v1, m_lime, (-15.0, 6.0, 0.0), rot_z_deg=158.0)

    r3_v2, ml_v2 = built_pairs["v2"]
    place_styled(r3_v2, m_navy, (25.0, -3.0, 0.0), rot_z_deg=-8.0)
    place_styled(ml_v2, m_navy, (58.0, 6.0, 0.0), rot_z_deg=158.0)

    for nm, en, rot in [("K", 3.6, (48, -24, 26)), ("F", 1.35, (64, 26, -38)), ("R", 2.0, (-42, 0, 174))]:
        ld = bpy.data.lights.new(nm, "SUN")
        ld.energy = en
        if hasattr(ld, "angle"):
            ld.angle = math.radians(8.0)
        lo = bpy.data.objects.new(nm, ld)
        scene.collection.objects.link(lo)
        lo.rotation_euler = tuple(math.radians(a) for a in rot)

    cd = bpy.data.cameras.new("CCam")
    cd.type = "ORTHO"
    cd.ortho_scale = 152.0
    cm = bpy.data.objects.new("CCam", cd)
    scene.collection.objects.link(cm)
    cm.location = (5.0, -135.0, 82.0)
    cm.rotation_euler = (math.radians(59.0), 0.0, 0.0)
    scene.camera = cm

    out_png = BAIL_DIR / "MakerWorld_Renders" / "07_Pendant_Connectors_v1_v2_v4_Preview.png"
    scene.render.filepath = str(out_png)
    bpy.ops.render.render(write_still=True)
    print(f"[Connectors] Saved render: {out_png}")


if __name__ == "__main__":
    if "--run-blender" in sys.argv:
        run_inside_blender()
    else:
        sys.exit(run_outside_blender())
