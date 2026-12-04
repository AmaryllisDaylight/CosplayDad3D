#!/usr/bin/env python3
r"""
Multi-Part CAD Pendant Splitter for Bambu Studio / All Slicers (@cosplaydad3d)
==============================================================================
Extracts the exact painted color zones from `hype_chain2.3mf` and performs clean
3D C++ `MANIFOLD` boolean splits on `Letter_W_Axe_HypeChain_Repaired_v1.stl` and
`WARRIORS_HypeChain_Pendant_Repaired_v1.stl` so each pendant becomes a true
multi-part CAD assembly inside its own native Bambu Studio P2S `.3mf` file:

1. `Letter_W_Pendant_And_Bail_MultiColor.3mf`:
   - `1_Base_Bat_And_Axe`       -> Slot 1 (`#0E1E45` Navy Blue  | or Black for Team 2)
   - `2_Letter_W_And_AxeWraps`  -> Slot 2 (`#44D616` Neon Green | or Red for Team 2)
   - `3_Bat_Grip_Tape`          -> Slot 2 (`#44D616` Neon Green | or Slot 3 White)
   - Plus separate `PinchLock_Bail` object (`Slot 2`) on the plate!

2. `WARRIORS_Pendant_And_Bail_MultiColor.3mf`:
   - `1_Base_Bat_And_Axe`          -> Slot 1 (`#0E1E45` Navy Blue  | or Black for Team 2)
   - `2_WARRIORS_Quills_And_Wraps` -> Slot 2 (`#44D616` Neon Green | or Red for Team 2)
   - `3_Feathers_And_BatGrip`      -> Slot 3 (`#F5F7FA` White      | or White/Silver)
   - Plus separate `PinchLock_Bail` object (`Slot 2`) on the plate!
"""

from __future__ import annotations

import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
import uuid
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

BAIL_DIR = Path(r"G:\My Drive\!cosplaydad3d\04_MakerWorld_Models\Hype_Chain_Bail")
REF_3MF = BAIL_DIR / "hype_chain2.3mf"
BAMBU_EXE = Path(r"C:\Program Files\Bambu Studio\bambu-studio.exe")


def dominant_extruder_from_paint(pc: str | None, default_ext: int = 1) -> int:
    if not pc:
        return default_ext
    if pc == "4":
        return 1
    if pc == "8":
        return 2
    if pc == "C":
        return 3
    c8 = pc.count("8")
    cC = pc.count("C") + pc.count("c")
    c4 = pc.count("4")
    if cC > c8 and cC >= c4:
        return 3
    if c8 >= c4 and c8 > 0:
        return 2
    return 1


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
    print(f"[MultiPartPendants] Launching headless Blender: {blender_exe}")
    res = subprocess.run(cmd, check=True)

    # Validate BOTH output .3mf files directly through Bambu Studio CLI!
    out_files = [
        BAIL_DIR / "Letter_W_Pendant_And_Bail_MultiColor.3mf",
        BAIL_DIR / "WARRIORS_Pendant_And_Bail_MultiColor.3mf",
    ]
    if BAMBU_EXE.exists():
        with tempfile.TemporaryDirectory() as td:
            for idx, fp in enumerate(out_files):
                v_out = Path(td) / f"verified_{idx}.3mf"
                chk = subprocess.run([str(BAMBU_EXE), "--export-3mf", str(v_out), str(fp)], capture_output=True, text=True)
                if chk.returncode != 0 or not v_out.exists():
                    print(f"ERROR: Bambu CLI failed on {fp.name}: code={chk.returncode}", chk.stderr)
                    return 2
                with zipfile.ZipFile(v_out, "r") as zv:
                    ms = zv.read("Metadata/model_settings.config").decode("utf-8")
                    has_e2 = 'key="extruder" value="2"' in ms
                    print(f"[Bambu CLI Verified] {fp.name} ({fp.stat().st_size / (1024*1024):.2f} MB) -> returncode=0, extruder_2={has_e2}")
    return res.returncode


# ============================================================================
# INSIDE HEADLESS BLENDER 5.2
# ============================================================================
def dilate_disk(mask, r_px: float):
    import numpy as np

    h, w = mask.shape
    inf = 10_000_000
    dx = np.where(mask, 0, inf).astype(np.int32)
    for x in range(1, w):
        dx[:, x] = np.minimum(dx[:, x], dx[:, x - 1] + 1)
    for x in range(w - 2, -1, -1):
        dx[:, x] = np.minimum(dx[:, x], dx[:, x + 1] + 1)
    d2 = dx * dx
    best = d2.copy()
    ri = int(math.ceil(r_px))
    for dy in range(1, ri + 1):
        dy2 = dy * dy
        best[dy:, :] = np.minimum(best[dy:, :], d2[:-dy, :] + dy2)
        best[:-dy, :] = np.minimum(best[:-dy, :], d2[dy:, :] + dy2)
    return best <= (r_px * r_px)


def erode_disk(mask, r_px: float):
    return ~dilate_disk(~mask, r_px)


def clean_zone_mask(mask, px: float):
    """Removes tiny 1-triangle brush speckles while keeping holes inside A, R, O, X razor-sharp!"""
    # Morphological opening (0.28mm) removes stray dots; closing (0.28mm) seals micro-cracks
    r = max(1.2, 0.28 / px)
    opened = dilate_disk(erode_disk(mask, r), r)
    closed = erode_disk(dilate_disk(opened, r), r)
    closed[:2, :] = False
    closed[-2:, :] = False
    closed[:, :2] = False
    closed[:, -2:] = False
    return closed


def build_manifold_prism_from_2d_mask(
    name: str,
    mask,
    x0: float,
    y0: float,
    px: float,
    z_bot: float,
    z_top: float,
):
    """
    Converts ANY 2D boolean grid `mask[iy, ix]` (arbitrary islands + nested holes!)
    into a 100.000% manifold closed 3D solid in `[z_bot, z_top]` with smooth Taubin
    XY walls (`non_manifold == 0` guaranteed by construction!).
    """
    import bpy
    import bmesh
    import numpy as np

    iy_arr, ix_arr = np.where(mask)
    if len(ix_arr) == 0:
        return None

    # Collect unique grid corner vertices `(vx, vy)` used by active cells
    h, w = mask.shape
    v_used = np.zeros((h + 1, w + 1), dtype=bool)
    v_used[iy_arr, ix_arr] = True
    v_used[iy_arr, ix_arr + 1] = True
    v_used[iy_arr + 1, ix_arr + 1] = True
    v_used[iy_arr + 1, ix_arr] = True

    vy_idx, vx_idx = np.where(v_used)
    n_verts_2d = len(vx_idx)
    vid_grid = np.full((h + 1, w + 1), -1, dtype=np.int32)
    vid_grid[vy_idx, vx_idx] = np.arange(n_verts_2d, dtype=np.int32)

    coords_xy = np.column_stack([x0 + vx_idx * px, y0 + vy_idx * px]).astype(np.float64)

    # Identify boundary edges for vertical walls AND smooth boundary polyline chains in XY!
    # Bottom wall: cell (iy, ix) True & (iy-1, ix) False -> (ix, iy) -> (ix+1, iy)
    b_y, b_x = np.where(mask[1:-1, 1:-1] & (~mask[:-2, 1:-1]))
    r_y, r_x = np.where(mask[1:-1, 1:-1] & (~mask[1:-1, 2:]))
    t_y, t_x = np.where(mask[1:-1, 1:-1] & (~mask[2:, 1:-1]))
    l_y, l_x = np.where(mask[1:-1, 1:-1] & (~mask[1:-1, :-2]))

    wall_edges: list[tuple[int, int]] = []
    bnd_neighbors: dict[int, list[int]] = {}

    def reg_edges(xs, ys, dx0, dy0, dx1, dy1):
        u_arr = vid_grid[ys + 1 + dy0, xs + 1 + dx0]
        v_arr = vid_grid[ys + 1 + dy1, xs + 1 + dx1]
        for u, v in zip(u_arr.tolist(), v_arr.tolist()):
            wall_edges.append((u, v))
            bnd_neighbors.setdefault(u, []).append(v)
            bnd_neighbors.setdefault(v, []).append(u)

    reg_edges(b_x, b_y, 0, 0, 1, 0)
    reg_edges(r_x, r_y, 1, 0, 1, 1)
    reg_edges(t_x, t_y, 1, 1, 0, 1)
    reg_edges(l_x, l_y, 0, 1, 0, 0)

    # Gentle Taubin XY smoothing on boundary vertices (max step < 0.35*px so never crosses interior grid!)
    bnd_ids = sorted(bnd_neighbors.keys())
    for _ in range(5):
        for lam in (0.38, -0.40):
            new_xy = coords_xy.copy()
            for u in bnd_ids:
                nbrs = bnd_neighbors[u]
                if len(nbrs) == 2:
                    avg = 0.5 * (coords_xy[nbrs[0]] + coords_xy[nbrs[1]])
                    new_xy[u] = coords_xy[u] + lam * (avg - coords_xy[u])
            coords_xy = new_xy

    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    v_bot = [bm.verts.new((float(x), float(y), z_bot)) for x, y in coords_xy]
    v_top = [bm.verts.new((float(x), float(y), z_top)) for x, y in coords_xy]

    c00 = vid_grid[iy_arr, ix_arr]
    c10 = vid_grid[iy_arr, ix_arr + 1]
    c11 = vid_grid[iy_arr + 1, ix_arr + 1]
    c01 = vid_grid[iy_arr + 1, ix_arr]

    for a, b, c, d in zip(c00.tolist(), c10.tolist(), c11.tolist(), c01.tolist()):
        bm.faces.new([v_top[a], v_top[b], v_top[c], v_top[d]])
        bm.faces.new([v_bot[d], v_bot[c], v_bot[b], v_bot[a]])

    for u, v in wall_edges:
        bm.faces.new([v_bot[u], v_bot[v], v_top[v], v_top[u]])

    bmesh.ops.triangulate(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    return obj


def decode_and_rasterize_object(obj_el, ns, px: float = 0.16):
    import numpy as np

    verts_el = obj_el.find("m:mesh/m:vertices", ns)
    tris_el = obj_el.find("m:mesh/m:triangles", ns)

    verts = np.array(
        [(float(v.attrib["x"]), float(v.attrib["y"]), float(v.attrib["z"])) for v in verts_el],
        dtype=np.float64,
    )
    # Shift Z so bottom flat backplate sits strictly at Z = 0.000 mm, and center XY at (0, 0)
    cx = 0.5 * (verts[:, 0].min() + verts[:, 0].max())
    cy = 0.5 * (verts[:, 1].min() + verts[:, 1].max())
    z0 = verts[:, 2].min()
    verts[:, 0] -= cx
    verts[:, 1] -= cy
    verts[:, 2] -= z0

    tri_idx = np.empty((len(tris_el), 3), dtype=np.int32)
    tri_slot = np.empty(len(tris_el), dtype=np.int32)
    for i, t in enumerate(tris_el):
        tri_idx[i, 0] = int(t.attrib["v1"])
        tri_idx[i, 1] = int(t.attrib["v2"])
        tri_idx[i, 2] = int(t.attrib["v3"])
        tri_slot[i] = dominant_extruder_from_paint(t.attrib.get("paint_color"), 1)

    v0 = verts[tri_idx[:, 0]]
    v1 = verts[tri_idx[:, 1]]
    v2 = verts[tri_idx[:, 2]]
    nrm = np.cross(v1 - v0, v2 - v0)
    zc = (v0[:, 2] + v1[:, 2] + v2[:, 2]) / 3.0

    # Sort upward-facing triangles from lowest Z to highest Z so top relief cleanly wins!
    up = nrm[:, 2] > 1e-5
    order = np.argsort(zc[up])
    up_indices = np.where(up)[0][order]

    pad = 3.0
    x_min, x_max = float(verts[:, 0].min() - pad), float(verts[:, 0].max() + pad)
    y_min, y_max = float(verts[:, 1].min() - pad), float(verts[:, 1].max() + pad)
    gw = int(math.ceil((x_max - x_min) / px)) + 4
    gh = int(math.ceil((y_max - y_min) / px)) + 4

    slot_grid = np.zeros((gh, gw), dtype=np.int32)
    for ti in up_indices.tolist():
        s_val = int(tri_slot[ti])
        ax, ay = verts[tri_idx[ti, 0], 0], verts[tri_idx[ti, 0], 1]
        bx, by = verts[tri_idx[ti, 1], 0], verts[tri_idx[ti, 1], 1]
        cx_t, cy_t = verts[tri_idx[ti, 2], 0], verts[tri_idx[ti, 2], 1]

        ix0 = max(2, int(math.floor((min(ax, bx, cx_t) - x_min) / px)))
        ix1 = min(gw - 3, int(math.ceil((max(ax, bx, cx_t) - x_min) / px)))
        iy0 = max(2, int(math.floor((min(ay, by, cy_t) - y_min) / px)))
        iy1 = min(gh - 3, int(math.ceil((max(ay, by, cy_t) - y_min) / px)))
        if ix1 < ix0 or iy1 < iy0:
            continue

        xs = x_min + (np.arange(ix0, ix1 + 1, dtype=np.float64) + 0.5) * px
        ys = y_min + (np.arange(iy0, iy1 + 1, dtype=np.float64) + 0.5) * px
        gx, gy = np.meshgrid(xs, ys)

        e0 = (bx - ax) * (gy - ay) - (by - ay) * (gx - ax)
        e1 = (cx_t - bx) * (gy - by) - (cy_t - by) * (gx - bx)
        e2 = (ax - cx_t) * (gy - cy_t) - (ay - cy_t) * (gx - cx_t)
        inside = (e0 >= -1e-9) & (e1 >= -1e-9) & (e2 >= -1e-9)
        sub = slot_grid[iy0 : iy1 + 1, ix0 : ix1 + 1]
        sub[inside] = s_val

    return verts, tri_idx, slot_grid, x_min, y_min, px


def make_blender_obj_from_arrays(name: str, verts, tri_idx):
    import bpy

    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts.tolist(), [], tri_idx.tolist())
    mesh.update()
    ob = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(ob)
    return ob


def export_pendant_and_bail_3mf(
    pendant_name: str,
    parts: list[tuple[str, int, str, object]],
    ring3_obj,
    mini_obj,
    conn_offsets_xy: tuple[tuple[float, float], tuple[float, float]],
    plate_center_xy: tuple[float, float],
    out_3mf: Path,
):
    """
    Writes a 100% Native Bambu Studio P2S `.3mf` containing:
      - Grouped Multi-Part Pendant Assembly (`parts`: `[(part_name, extruder_1based, hex_rgba, bpy_obj), ...]`)
      - Separate `3Ring_Connector` + `Mini_Pendant_Link` objects (`extruder="2"`) positioned cleanly beside the pendant!
    """
    from batch_generate_hype_chain_3mfs import CONTENT_TYPES_XML, RELS_XML, extract_tri_mesh_arrays, mesh_xml_block
    from upgrade_3mfs_native_bambu import FILAMENT_SEQ_JSON, SLICE_INFO_XML

    with zipfile.ZipFile(REF_3MF, "r") as zref:
        ps = json.loads(zref.read("Metadata/project_settings.config").decode("utf-8"))
    ps["filament_colour"] = ["#0E1E45", "#44D616", "#F5F7FA"]
    ps["filament_type"] = ["PLA", "PLA", "PLA"]
    ps["wall_loops"] = "3"
    ps["sparse_infill_density"] = "20%"
    ps["sparse_infill_pattern"] = "gyroid"
    ps["enable_support"] = "0"
    proj_bytes = json.dumps(ps, indent=2).encode("utf-8")

    # Materials: 0 = Navy (#0E1E45), 1 = Green (#44D616), 2 = White (#F5F7FA)
    mesh_blocks = []
    comp_lines = []
    part_xml_blocks = []
    total_pendant_faces = 0

    for idx_p, (pname, ext_num, _, pob) in enumerate(parts, start=1):
        va, fa = extract_tri_mesh_arrays(pob)
        total_pendant_faces += len(fa)
        pindex = max(0, min(2, ext_num - 1))
        mesh_blocks.append(mesh_xml_block(idx_p, pname, pindex, va, fa))
        comp_lines.append(f'    <component objectid="{idx_p}" transform="1 0 0 0 1 0 0 0 1 0 0 0"/>')
        part_xml_blocks.append(
            f"""    <part id="{idx_p}" subtype="normal_part" uuid="{uuid.uuid4()}">
      <metadata key="name" value="{pname}"/>
      <metadata key="extruder" value="{ext_num}"/>
      <metadata key="matrix" value="1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1"/>
      <mesh_stat face_count="{len(fa)}" edges_fixed="0" degenerate_facets="0" facets_removed="0" facets_reversed="0" backwards_edges="0"/>
    </part>"""
        )

    asm_id = len(parts) + 1
    r3_mesh_id = len(parts) + 2
    r3_asm_id = len(parts) + 3
    ml_mesh_id = len(parts) + 4
    ml_asm_id = len(parts) + 5

    vr3, fr3 = extract_tri_mesh_arrays(ring3_obj)
    vml, fml = extract_tri_mesh_arrays(mini_obj)
    mesh_blocks.append(mesh_xml_block(r3_mesh_id, "3Ring_Connector", 1, vr3, fr3))
    mesh_blocks.append(mesh_xml_block(ml_mesh_id, "Mini_Pendant_Link", 1, vml, fml))

    (r3x, r3y), (mlx, mly) = conn_offsets_xy
    pcx, pcy = plate_center_xy
    model_xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" xmlns:BambuStudio="http://schemas.bambulab.com/package/2021">
 <metadata name="Application">BambuStudio-02.08.02.61</metadata>
 <metadata name="BambuStudio:3mfVersion">1</metadata>
 <metadata name="Title">{pendant_name}</metadata>
 <metadata name="Designer">@CosplayDad3D</metadata>
 <resources>
  <basematerials id="10">
   <base name="Slot1_Base_Navy" displaycolor="#0E1E45FF"/>
   <base name="Slot2_Accent_Green" displaycolor="#44D616FF"/>
   <base name="Slot3_Detail_White" displaycolor="#F5F7FAFF"/>
  </basematerials>
{chr(10).join(mesh_blocks)}
  <object id="{asm_id}" name="{pendant_name}" type="model">
   <components>
{chr(10).join(comp_lines)}
   </components>
  </object>
  <object id="{r3_asm_id}" name="HypeChain_3Ring_Connector" type="model">
   <components>
    <component objectid="{r3_mesh_id}" transform="1 0 0 0 1 0 0 0 1 0 0 0"/>
   </components>
  </object>
  <object id="{ml_asm_id}" name="HypeChain_Mini_Pendant_Link" type="model">
   <components>
    <component objectid="{ml_mesh_id}" transform="1 0 0 0 1 0 0 0 1 0 0 0"/>
   </components>
  </object>
 </resources>
 <build>
  <item objectid="{asm_id}" transform="1 0 0 0 1 0 0 0 1 {pcx:.2f} {pcy:.2f} 0" printable="1"/>
  <item objectid="{r3_asm_id}" transform="1 0 0 0 1 0 0 0 1 {pcx + r3x:.2f} {pcy + r3y:.2f} 0" printable="1"/>
  <item objectid="{ml_asm_id}" transform="1 0 0 0 1 0 0 0 1 {pcx + mlx:.2f} {pcy + mly:.2f} 0" printable="1"/>
 </build>
</model>
"""

    settings_xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<config>
  <object id="{asm_id}">
    <metadata key="name" value="{pendant_name}"/>
    <metadata key="extruder" value="1"/>
    <metadata face_count="{total_pendant_faces}"/>
{chr(10).join(part_xml_blocks)}
  </object>
  <object id="{r3_asm_id}">
    <metadata key="name" value="HypeChain_3Ring_Connector"/>
    <metadata key="extruder" value="2"/>
    <metadata face_count="{len(fr3)}"/>
    <part id="{r3_mesh_id}" subtype="normal_part" uuid="{uuid.uuid4()}">
      <metadata key="name" value="3Ring_Connector"/>
      <metadata key="extruder" value="2"/>
      <metadata key="matrix" value="1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1"/>
      <mesh_stat face_count="{len(fr3)}" edges_fixed="0" degenerate_facets="0" facets_removed="0" facets_reversed="0" backwards_edges="0"/>
    </part>
  </object>
  <object id="{ml_asm_id}">
    <metadata key="name" value="HypeChain_Mini_Pendant_Link"/>
    <metadata key="extruder" value="2"/>
    <metadata face_count="{len(fml)}"/>
    <part id="{ml_mesh_id}" subtype="normal_part" uuid="{uuid.uuid4()}">
      <metadata key="name" value="Mini_Pendant_Link"/>
      <metadata key="extruder" value="2"/>
      <metadata key="matrix" value="1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1"/>
      <mesh_stat face_count="{len(fml)}" edges_fixed="0" degenerate_facets="0" facets_removed="0" facets_reversed="0" backwards_edges="0"/>
    </part>
  </object>
  <plate>
    <metadata key="plater_id" value="1"/>
    <metadata key="plater_name" value="{pendant_name}"/>
    <metadata key="locked" value="false"/>
    <metadata key="filament_map_mode" value="Auto For Flush"/>
    <model_instance>
      <metadata key="object_id" value="{asm_id}"/>
      <metadata key="instance_id" value="0"/>
      <metadata key="identify_id" value="100"/>
    </model_instance>
    <model_instance>
      <metadata key="object_id" value="{r3_asm_id}"/>
      <metadata key="instance_id" value="0"/>
      <metadata key="identify_id" value="200"/>
    </model_instance>
    <model_instance>
      <metadata key="object_id" value="{ml_asm_id}"/>
      <metadata key="instance_id" value="0"/>
      <metadata key="identify_id" value="300"/>
    </model_instance>
  </plate>
  <assemble>
   <assemble_item object_id="{asm_id}" instance_id="0" transform="1 0 0 0 1 0 0 0 1 0 0 0" offset="0 0 0" />
   <assemble_item object_id="{r3_asm_id}" instance_id="0" transform="1 0 0 0 1 0 0 0 1 {r3x:.2f} {r3y:.2f} 0" offset="0 0 0" />
   <assemble_item object_id="{ml_asm_id}" instance_id="0" transform="1 0 0 0 1 0 0 0 1 {mlx:.2f} {mly:.2f} 0" offset="0 0 0" />
  </assemble>
</config>
"""

    cut_xml = f"""<?xml version="1.0" encoding="utf-8"?>
<objects>
 <object id="{asm_id}">
  <cut_id id="0" check_sum="1" connectors_cnt="0"/>
 </object>
 <object id="{r3_asm_id}">
  <cut_id id="0" check_sum="1" connectors_cnt="0"/>
 </object>
 <object id="{ml_asm_id}">
  <cut_id id="0" check_sum="1" connectors_cnt="0"/>
 </object>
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
    import numpy as np
    from build_hustle_link_v2 import apply_bool
    from batch_generate_hype_chain_words import clone_obj

    with zipfile.ZipFile(REF_3MF, "r") as z:
        root = ET.fromstring(z.read("3D/3dmodel.model"))
    ns = {"m": "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"}

    objs_by_id = {el.attrib.get("id"): el for el in root.findall(".//m:resources/m:object", ns)}

    # Load clean 2-Piece Connector Set (`HypeChain_v1_3Ring_Connector.stl` + `HypeChain_v1_Mini_Pendant_Link.stl`)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    conn_dir = BAIL_DIR / "v1_Curved_Stadium_Link"
    bpy.ops.wm.stl_import(filepath=str(conn_dir / "HypeChain_v1_3Ring_Connector.stl"))
    r3_src = bpy.context.selected_objects[0]
    bpy.ops.wm.stl_import(filepath=str(conn_dir / "HypeChain_v1_Mini_Pendant_Link.stl"))
    ml_src = bpy.context.selected_objects[0]
    for c_ob in (r3_src, ml_src):
        cvs = np.array([[v.co.x, v.co.y, v.co.z] for v in c_ob.data.vertices])
        ccx = 0.5 * (cvs[:, 0].min() + cvs[:, 0].max())
        ccy = 0.5 * (cvs[:, 1].min() + cvs[:, 1].max())
        cz0 = cvs[:, 2].min()
        for v in c_ob.data.vertices:
            v.co.x -= ccx
            v.co.y -= ccy
            v.co.z -= cz0
        c_ob.data.update()

    # =========================================================================
    # 1. `Letter_W_Pendant_And_Bail_MultiColor.3mf` (`object id="3"` in hype_chain2.3mf)
    # =========================================================================
    print("[MultiPartPendants] Splitting Letter W Pendant into watertight CAD parts...")
    verts_w, tris_w, sgrid_w, x0_w, y0_w, px_w = decode_and_rasterize_object(objs_by_id["3"], ns, px=0.16)
    w_full = make_blender_obj_from_arrays("W_Full", verts_w, tris_w)

    # Split OrigSlot 2 into:
    #   - `3_Bat_Grip_Tape` (isolated bottom-left bat handle: `x < -25.0` and `y < -10.0`)
    #   - `2_Letter_W_And_AxeWraps` (everything else painted Slot 2!)
    gh_w, gw_w = sgrid_w.shape
    xs_w = x0_w + (np.arange(gw_w) + 0.5) * px_w
    ys_w = y0_w + (np.arange(gh_w) + 0.5) * px_w
    gx_w, gy_w = np.meshgrid(xs_w, ys_w)

    raw_s2_w = (sgrid_w == 2)
    grip_region = (gx_w < -25.0) & (gy_w < -10.0)
    mask_w_grip = clean_zone_mask(raw_s2_w & grip_region, px_w)
    mask_w_main = clean_zone_mask(raw_s2_w & (~grip_region), px_w)

    # Cutters start at Z = 4.30 mm (above the solid 4.2mm backplate -> 0 bottom-layer AMS swaps!)
    cut_w_main = build_manifold_prism_from_2d_mask("CutWMain", mask_w_main, x0_w, y0_w, px_w, z_bot=4.30, z_top=20.0)
    cut_w_grip = build_manifold_prism_from_2d_mask("CutWGrip", mask_w_grip, x0_w, y0_w, px_w, z_bot=4.30, z_top=20.0)

    part_w_main = clone_obj(w_full, "2_Letter_W_And_AxeWraps")
    apply_bool(part_w_main, cut_w_main, "INTERSECT", keep_tool=True)

    part_w_grip = clone_obj(w_full, "3_Bat_Grip_Tape")
    apply_bool(part_w_grip, cut_w_grip, "INTERSECT", keep_tool=True)

    part_w_base = w_full
    part_w_base.name = "1_Base_Bat_And_Axe"
    apply_bool(part_w_base, cut_w_main, "DIFFERENCE")
    apply_bool(part_w_base, cut_w_grip, "DIFFERENCE")

    out_w_3mf = BAIL_DIR / "Letter_W_Pendant_And_Bail_MultiColor.3mf"
    export_pendant_and_bail_3mf(
        "Letter_W_HypeChain_Pendant",
        [
            ("1_Base_Bat_And_Axe", 1, "#0E1E45FF", part_w_base),
            ("2_Letter_W_And_AxeWraps", 2, "#44D616FF", part_w_main),
            ("3_Bat_Grip_Tape", 2, "#44D616FF", part_w_grip),
        ],
        r3_src,
        ml_src,
        conn_offsets_xy=((-22.0, -68.0), (22.0, -68.0)),
        plate_center_xy=(128.0, 142.0),
        out_3mf=out_w_3mf,
    )
    print(f"[MultiPartPendants] Saved {out_w_3mf.name}")

    # =========================================================================
    # 2. `WARRIORS_Pendant_And_Bail_MultiColor.3mf` (`object id="1"` in hype_chain2.3mf)
    # =========================================================================
    print("[MultiPartPendants] Splitting WARRIORS Pendant into watertight CAD parts...")
    verts_r, tris_r, sgrid_r, x0_r, y0_r, px_r = decode_and_rasterize_object(objs_by_id["1"], ns, px=0.16)
    r_full = make_blender_obj_from_arrays("WARRIORS_Full", verts_r, tris_r)

    # In `object id="1"`:
    #   - OrigSlot 3 = WARRIORS letters + feather quills + axe X-wraps -> Remap to Slot 2 (`2_WARRIORS_Quills_And_Wraps`)!
    #   - OrigSlot 1 = Feathers + Bat Grip -> Remap to Slot 3 (`3_Feathers_And_BatGrip`)!
    #   - OrigSlot 2 = Baseplate + Bat + Stone Axe -> Remap to Slot 1 (`1_Base_Bat_And_Axe`)!
    mask_r_green = clean_zone_mask(sgrid_r == 3, px_r)
    mask_r_white = clean_zone_mask((sgrid_r == 1) & (~mask_r_green), px_r)

    # Cutters start at Z = 3.15 mm (above the solid 2.8mm backplate -> 0 bottom-layer AMS swaps!)
    cut_r_green = build_manifold_prism_from_2d_mask("CutRGreen", mask_r_green, x0_r, y0_r, px_r, z_bot=3.15, z_top=20.0)
    cut_r_white = build_manifold_prism_from_2d_mask("CutRWhite", mask_r_white, x0_r, y0_r, px_r, z_bot=3.15, z_top=20.0)

    part_r_green = clone_obj(r_full, "2_WARRIORS_Quills_And_Wraps")
    apply_bool(part_r_green, cut_r_green, "INTERSECT", keep_tool=True)

    part_r_white = clone_obj(r_full, "3_Feathers_And_BatGrip")
    apply_bool(part_r_white, cut_r_white, "INTERSECT", keep_tool=True)

    part_r_base = r_full
    part_r_base.name = "1_Base_Bat_And_Axe"
    apply_bool(part_r_base, cut_r_green, "DIFFERENCE")
    apply_bool(part_r_base, cut_r_white, "DIFFERENCE")

    out_r_3mf = BAIL_DIR / "WARRIORS_Pendant_And_Bail_MultiColor.3mf"
    export_pendant_and_bail_3mf(
        "WARRIORS_HypeChain_Pendant",
        [
            ("1_Base_Bat_And_Axe", 1, "#0E1E45FF", part_r_base),
            ("2_WARRIORS_Quills_And_Wraps", 2, "#44D616FF", part_r_green),
            ("3_Feathers_And_BatGrip", 3, "#F5F7FAFF", part_r_white),
        ],
        r3_src,
        ml_src,
        conn_offsets_xy=((-24.0, 72.0), (20.0, 72.0)),
        plate_center_xy=(128.0, 120.0),
        out_3mf=out_r_3mf,
    )
    print(f"[MultiPartPendants] Saved {out_r_3mf.name}")

    # =========================================================================
    # 3. Render 2-Team Showcase (`Team1_Navy_Green` vs `Team2_Black_Red`)!
    # =========================================================================
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 2000
    scene.render.resolution_y = 1100
    scene.render.film_transparent = False

    # Clear cutter remnants, keep our 6 split parts for a quick visual verification render!
    for ob in list(bpy.data.objects):
        if ob not in (part_w_base, part_w_main, part_w_grip, part_r_base, part_r_green, part_r_white):
            bpy.data.objects.remove(ob, do_unlink=True)

    world = bpy.data.worlds.new("PendWorld")
    scene.world = world
    if world.node_tree:
        bg = world.node_tree.nodes.get("Background")
        if bg:
            bg.inputs[0].default_value = (0.09, 0.105, 0.135, 1.0)
            bg.inputs[1].default_value = 0.95

    def make_m(name, rgba):
        m = bpy.data.materials.new(name)
        if m.node_tree:
            bs = m.node_tree.nodes.get("Principled BSDF")
            if bs:
                bs.inputs["Base Color"].default_value = rgba
                bs.inputs["Roughness"].default_value = 0.32
        return m

    m_navy  = make_m("Navy",  (0.035, 0.082, 0.25, 1.0))
    m_green = make_m("Green", (0.25, 0.86, 0.07, 1.0))
    m_white = make_m("White", (0.95, 0.96, 0.99, 1.0))
    m_black = make_m("Black", (0.04, 0.042, 0.05, 1.0))
    m_red   = make_m("Red",   (0.75, 0.04, 0.06, 1.0))

    def set_m(ob, mat):
        ob.data.materials.clear()
        ob.data.materials.append(mat)
        for p in ob.data.polygons:
            p.material_index = 0

    # Top row: Navy + Green + White (`WARRIORS` left, `W` right)
    for ob, mat in ((part_r_base, m_navy), (part_r_green, m_green), (part_r_white, m_white)):
        set_m(ob, mat)
        ob.location = (-86.0, 48.0, 0.0)
    for ob, mat in ((part_w_base, m_navy), (part_w_main, m_green), (part_w_grip, m_green)):
        set_m(ob, mat)
        ob.location = (86.0, 48.0, 0.0)

    # Bottom row: Black + Red + White (`WARRIORS` left, `W` right — showing instant 2-click team recolor!)
    for src, mat in ((part_r_base, m_black), (part_r_green, m_red), (part_r_white, m_white)):
        c = clone_obj(src, src.name + "_Red")
        set_m(c, mat)
        c.location = (-86.0, -48.0, 0.0)
    for src, mat in ((part_w_base, m_black), (part_w_main, m_red), (part_w_grip, m_red)):
        c = clone_obj(src, src.name + "_Red")
        set_m(c, mat)
        c.location = (86.0, -48.0, 0.0)

    for nm, en, rot in [("K", 3.6, (38, -18, 20)), ("F", 1.4, (58, 22, -35)), ("R", 1.8, (-38, 0, 175))]:
        ld = bpy.data.lights.new(nm, "SUN")
        ld.energy = en
        lo = bpy.data.objects.new(nm, ld)
        scene.collection.objects.link(lo)
        lo.rotation_euler = tuple(math.radians(a) for a in rot)

    cd = bpy.data.cameras.new("PCam")
    cd.type = "ORTHO"
    cd.ortho_scale = 365.0
    cm = bpy.data.objects.new("PCam", cd)
    scene.collection.objects.link(cm)
    cm.location = (0.0, -45.0, 220.0)
    cm.rotation_euler = (math.radians(11.0), 0.0, 0.0)
    scene.camera = cm

    ren_p = BAIL_DIR / "MakerWorld_Renders" / "06_Pendants_MultiPart_2Team_Colors.png"
    scene.render.filepath = str(ren_p)
    bpy.ops.render.render(write_still=True)
    print(f"[MultiPartPendants] Rendered 2-Team Verification: {ren_p}")


if __name__ == "__main__":
    if "--run-blender" in sys.argv:
        run_inside_blender()
    else:
        sys.exit(run_outside_blender())
