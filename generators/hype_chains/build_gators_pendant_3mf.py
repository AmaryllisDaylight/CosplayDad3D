#!/usr/bin/env python3
r"""
Gators Emblem Multi-Color Bambu Studio `.3MF` Builder (@cosplaydad3d)
=====================================================================
Processes the raw Tripo `gators emblem 3d model.stl` into:
1. Dead-flat `Z = 0.0000 mm` print-ready pendant (`Gators_Emblem_Pendant_v1.stl`, ~280k tris)
   with all Tripo back pillowing/dimples leveled flush to the build plate (`Supports: OFF`).
2. True 2-Part Watertight CAD Multi-Color Bambu Studio `.3mf` (`Gators_Emblem_Pendant_Profile.3mf`):
   - `1_Gators_Base_Blue`     -> Extruder / AMS Slot 1 (`#1E4EA8` Royal Gator Blue)
   - `2_Gators_Relief_Orange` -> Extruder / AMS Slot 2 (`#FA4616` Gator Orange)
   Verified directly via `bambu-studio.exe --export-3mf`.
3. Studio 4-view verification render (Front, 3/4 Angled, Side Profile, Flat Blue Back)
   plus MatCap/Color Cover Render in `MW_59_Gators_Emblem_Pendant/07_Real_Print_Photos/`.
"""

from __future__ import annotations

import argparse
import json
import math
import shutil
import struct
import subprocess
import sys
import tempfile
import uuid
import zipfile
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

BAMBU_EXE = Path(r"C:\Program Files\Bambu Studio\bambu-studio.exe")


def compute_exact_2color_masks(stl_path: Path, out_npz: Path) -> None:
    """
    Outside Blender (fast NumPy + SciPy):
    Rasterizes the exact 0.14mm front heightmap of `gators emblem 3d model.stl`,
    extracts the 3D relief plateaus bounded by slope cliffs, applies the verified
    Gator Blue / Gator Orange plateau assignment + Higher-Z Cliff Rule, and saves
    both `orange_mask` and `back_plug_mask` to `out_npz`.
    """
    import numpy as np
    from scipy import ndimage

    print(f"[Gators3MF] Rasterizing 0.14mm heightmap from {stl_path.name}...")
    with open(stl_path, "rb") as f:
        hdr = f.read(84)
        n = struct.unpack("<I", hdr[80:84])[0]
        dt = np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])
        arr = np.fromfile(f, dtype=dt, count=n)

    v = arr["v"].astype(np.float32)
    p = np.empty_like(v)
    p[:, :, 0] = v[:, :, 0]
    p[:, :, 1] = v[:, :, 2]
    p[:, :, 2] = 8.95 - v[:, :, 1]

    e1 = p[:, 1, :] - p[:, 0, :]
    e2 = p[:, 2, :] - p[:, 0, :]
    fn = np.cross(e1, e2)
    fn_len = np.linalg.norm(fn, axis=1, keepdims=True)
    fn_unit = fn / np.maximum(fn_len, 1e-12)

    px = 0.14
    x0, x1 = -73.0, 73.0
    y0, y1 = -2.0, 152.0
    gw = int(np.ceil((x1 - x0) / px)) + 1
    gh = int(np.ceil((y1 - y0) / px)) + 1

    up_mask = fn_unit[:, 2] > 0.02
    p_up = p[up_mask]
    zc_up = p_up[:, :, 2].mean(axis=1)
    p_up = p_up[np.argsort(zc_up)]

    z_grid = np.full((gh, gw), -999.0, dtype=np.float32)
    # Note: keep Y increasing with row index (`iy = (y - y0) / px`) so `build_manifold_prism_from_2d_mask`
    # uses standard right-handed `(x0 + ix*px, y0 + iy*px)` coordinates directly!
    gx0 = (p_up[:, 0, 0] - x0) / px
    gy0 = (p_up[:, 0, 1] - y0) / px
    gx1 = (p_up[:, 1, 0] - x0) / px
    gy1 = (p_up[:, 1, 1] - y0) / px
    gx2 = (p_up[:, 2, 0] - x0) / px
    gy2 = (p_up[:, 2, 1] - y0) / px
    z0_t, z1_t, z2_t = p_up[:, 0, 2], p_up[:, 1, 2], p_up[:, 2, 2]

    cmin = np.maximum(0, np.floor(np.minimum(np.minimum(gx0, gx1), gx2)).astype(np.int32))
    cmax = np.minimum(gw - 1, np.ceil(np.maximum(np.maximum(gx0, gx1), gx2)).astype(np.int32))
    rmin = np.maximum(0, np.floor(np.minimum(np.minimum(gy0, gy1), gy2)).astype(np.int32))
    rmax = np.minimum(gh - 1, np.ceil(np.maximum(np.maximum(gy0, gy1), gy2)).astype(np.int32))

    denom = (gy1 - gy2) * (gx0 - gx2) + (gx2 - gx1) * (gy0 - gy2)
    valid_t = np.abs(denom) > 1e-7
    small = valid_t & ((cmax - cmin) <= 3) & ((rmax - rmin) <= 3)
    large = valid_t & (~small)

    s_idx = np.where(small)[0]
    sc0, sr0 = cmin[s_idx], rmin[s_idx]
    scmax, srmax = cmax[s_idx], rmax[s_idx]
    sgx0, sgy0 = gx0[s_idx], gy0[s_idx]
    sgx1, sgy1 = gx1[s_idx], gy1[s_idx]
    sgx2, sgy2 = gx2[s_idx], gy2[s_idx]
    sz0, sz1, sz2 = z0_t[s_idx], z1_t[s_idx], z2_t[s_idx]
    sden = denom[s_idx]

    for dr in range(4):
        rr = sr0 + dr
        in_r = rr <= srmax
        for dc in range(4):
            cc = sc0 + dc
            m = in_r & (cc <= scmax)
            if not np.any(m):
                continue
            px_c = cc[m].astype(np.float32) + 0.5
            py_r = rr[m].astype(np.float32) + 0.5
            w0 = ((sgy1[m] - sgy2[m]) * (px_c - sgx2[m]) + (sgx2[m] - sgx1[m]) * (py_r - sgy2[m])) / sden[m]
            w1 = ((sgy2[m] - sgy0[m]) * (px_c - sgx2[m]) + (sgx0[m] - sgx2[m]) * (py_r - sgy2[m])) / sden[m]
            w2 = 1.0 - w0 - w1
            hit = (w0 >= -1e-4) & (w1 >= -1e-4) & (w2 >= -1e-4)
            if not np.any(hit):
                continue
            hr = rr[m][hit]
            hc = cc[m][hit]
            hz = w0[hit] * sz0[m][hit] + w1[hit] * sz1[m][hit] + w2[hit] * sz2[m][hit]
            np.maximum.at(z_grid, (hr, hc), hz)

    for i in np.where(large)[0].tolist():
        r0_i, r1_i = rmin[i], rmax[i]
        c0_i, c1_i = cmin[i], cmax[i]
        cs = np.arange(c0_i, c1_i + 1, dtype=np.float32) + 0.5
        rs = np.arange(r0_i, r1_i + 1, dtype=np.float32) + 0.5
        cc_g, rr_g = np.meshgrid(cs, rs)
        d_i = denom[i]
        w0 = ((gy1[i] - gy2[i]) * (cc_g - gx2[i]) + (gx2[i] - gx1[i]) * (rr_g - gy2[i])) / d_i
        w1 = ((gy2[i] - gy0[i]) * (cc_g - gx2[i]) + (gx0[i] - gx2[i]) * (rr_g - gy2[i])) / d_i
        w2 = 1.0 - w0 - w1
        hit = (w0 >= -1e-4) & (w1 >= -1e-4) & (w2 >= -1e-4)
        hz = w0 * z0_t[i] + w1 * z1_t[i] + w2 * z2_t[i]
        sub = z_grid[r0_i : r1_i + 1, c0_i : c1_i + 1]
        sub[hit] = np.maximum(sub[hit], hz[hit])

    stl_occ = z_grid > -100.0
    closed_occ = ndimage.binary_closing(stl_occ, iterations=2)
    z_dil = ndimage.maximum_filter(z_grid, size=3)
    z_grid = np.where((~stl_occ) & closed_occ, z_dil, z_grid)
    stl_occ = z_grid > -100.0

    xs_mm = x0 + (np.arange(gw) + 0.5) * px
    ys_mm = y0 + (np.arange(gh) + 0.5) * px
    XX, YY = np.meshgrid(xs_mm, ys_mm)

    z_med = ndimage.median_filter(z_grid, size=3)
    gy_g, gx_g = np.gradient(np.where(stl_occ, z_med, 0.0), px)
    slope = np.hypot(gx_g, gy_g)

    plat_raw = stl_occ & (slope < 0.95) & ndimage.binary_erosion(stl_occ, iterations=1)
    lbl, n_lbl = ndimage.label(plat_raw)
    sizes = np.bincount(lbl.ravel())

    # Identify the exact Orange plateaus geometrically by (area, centroid, Z) so row-flip never changes IDs!
    seed_color = np.zeros_like(lbl, dtype=np.int32)
    seed_z = np.zeros_like(z_med, dtype=np.float32)

    for pid in range(1, n_lbl + 1):
        if sizes[pid] < 20:
            continue
        pm = lbl == pid
        area = sizes[pid] * px * px
        xm = float(XX[pm].mean())
        ym = float(YY[pm].mean())
        zm = float(np.median(z_med[pm]))
        x_span = float(XX[pm].max() - XX[pm].min())

        is_orange = False
        # 1. Thin outer circular ring: upper/side arc (area~800, x_span~136, Z~11.5) + bottom arc (area~235, ym~7.4, Z~12.2)
        if x_span > 130.0 and 10.8 < zm < 12.2:
            is_orange = True
        elif 180.0 < area < 300.0 and ym < 10.0 and 11.5 < zm < 13.0:
            is_orange = True
        # 2. Left & Right recessed side crescents (area~650, |xm|>45, Z~6.92)
        elif area > 450.0 and abs(xm) > 45.0 and zm < 8.5:
            is_orange = True
        # 3. Shield raised outer border: upper/side crest (area~600, x_span~96, Z~14.4) + bottom V-tip (area~54, ym~16.6, Z~14.74)
        elif 500.0 < area < 720.0 and 90.0 < x_span < 102.0 and 13.9 < zm < 15.1:
            is_orange = True
        elif 35.0 < area < 85.0 and abs(xm) < 3.0 and 14.0 < ym < 20.0 and zm > 14.2:
            is_orange = True
        # 4. Giant central 'G' main face (area~1965, Z~17.42)
        elif area > 1500.0 and zm > 17.0:
            is_orange = True
        # 5. 'GATORS' curved banner raised frame (area~452, x_span~105.8, ym~26.5, Z~16.43)
        elif 350.0 < area < 580.0 and x_span > 100.0 and ym < 35.0 and zm > 15.8:
            is_orange = True
        # 6. The 6 raised letters G, A, T, O, R, S inside banner (area in 95..260, ym in 24..38, Z > 16.0)
        elif 95.0 < area < 260.0 and 24.0 < ym < 38.0 and zm > 16.0:
            is_orange = True

        seed_color[pm] = 2 if is_orange else 1
        seed_z[pm] = zm

    # Find banner recessed interior plateau (`area ~ 941, ym ~ 30, Z ~ 14.74`) so swallowtail rule never touches it!
    banner_bg_pids = [
        pid
        for pid in range(1, n_lbl + 1)
        if sizes[pid] * px * px > 700.0
        and float(YY[lbl == pid].mean()) < 40.0
        and 14.0 < float(np.median(z_med[lbl == pid])) < 15.5
    ]
    is_banner_bg = np.isin(lbl, banner_bg_pids)

    # 7. Swallowtail raised V-notched ribbon borders (left & right of banner)
    swallowtail_v_border = (
        stl_occ
        & (np.abs(XX) >= 47.0)
        & (YY <= 32.35)
        & (z_med >= 11.85)
        & (z_med <= 14.10)
        & (~is_banner_bg)
        & (slope < 1.25)
    )
    seed_color[swallowtail_v_border] = 2
    seed_z[swallowtail_v_border] = z_med[swallowtail_v_border]

    # Higher-Z Cliff Rule across all transition cliffs
    blu_seeds = seed_color == 1
    org_seeds = seed_color == 2
    dist_blu, idx_blu = ndimage.distance_transform_edt(~blu_seeds, return_indices=True)
    dist_org, idx_org = ndimage.distance_transform_edt(~org_seeds, return_indices=True)
    nearest_z_blu = seed_z[idx_blu[0], idx_blu[1]]
    nearest_z_org = seed_z[idx_org[0], idx_org[1]]

    final_color = seed_color.copy()
    unassigned = stl_occ & (seed_color == 0)
    near_both = unassigned & (dist_blu * px < 2.5) & (dist_org * px < 2.5)
    final_color[unassigned & (~near_both) & (dist_blu <= dist_org)] = 1
    final_color[unassigned & (~near_both) & (dist_org < dist_blu)] = 2

    z_b = nearest_z_blu[near_both]
    z_o = nearest_z_org[near_both]
    z_here = z_med[near_both]
    d_b = dist_blu[near_both] * px
    d_o = dist_org[near_both] * px

    assign_nb = np.where(d_b <= d_o, 1, 2)
    org_higher = (z_o > z_b + 0.25) & (z_here > z_b + 0.18) & (d_o < 1.8)
    assign_nb = np.where(org_higher, 2, assign_nb)
    blu_higher = (z_b > z_o + 0.25) & (z_here > z_o + 0.18) & (d_b < 1.8)
    assign_nb = np.where(blu_higher, 1, assign_nb)
    final_color[near_both] = assign_nb

    outer_eroded = ndimage.binary_erosion(stl_occ, iterations=int(round(0.65 / px)))
    final_color[stl_occ & (~outer_eroded)] = 1
    final_color[(YY > 130.0) & stl_occ] = 1

    orange_mask = final_color == 2
    orange_mask = ndimage.binary_opening(orange_mask, structure=np.ones((3, 3)))
    orange_mask = ndimage.binary_closing(orange_mask, structure=np.ones((3, 3)))
    orange_mask[:2, :] = False
    orange_mask[-2:, :] = False
    orange_mask[:, :2] = False
    orange_mask[:, -2:] = False

    # Back-plug mask (inset 0.70mm inside silhouette so outer beveled wall is untouched, filling all back dimples flush to Z=0!)
    back_plug_mask = ndimage.binary_erosion(stl_occ, iterations=int(round(0.70 / px)))
    back_plug_mask = ndimage.binary_opening(back_plug_mask, structure=np.ones((3, 3)))
    back_plug_mask[:2, :] = False
    back_plug_mask[-2:, :] = False
    back_plug_mask[:, :2] = False
    back_plug_mask[:, -2:] = False

    np.savez_compressed(
        out_npz,
        orange_mask=orange_mask,
        back_plug_mask=back_plug_mask,
        x0=float(x0),
        y0=float(y0),
        px=float(px),
    )
    print(f"[Gators3MF] Computed exact masks: orange_px={orange_mask.sum():,}, back_plug_px={back_plug_mask.sum():,}")


def export_bambu_gators_3mf(
    assembly_name: str,
    parts: list[tuple[str, int, str, object]],
    out_3mf: Path,
    ref_3mf: Path,
    bail_obj=None,
    bail_offset_xy: tuple[float, float] = (0.0, 0.0),
) -> None:
    """Writes a 100% Native Bambu Studio P2S `.3mf` with Gator Blue (`#1E4EA8`) & Gator Orange (`#FA4616`)."""
    from batch_generate_hype_chain_3mfs import CONTENT_TYPES_XML, RELS_XML, extract_tri_mesh_arrays, mesh_xml_block
    from upgrade_3mfs_native_bambu import FILAMENT_SEQ_JSON, SLICE_INFO_XML

    with zipfile.ZipFile(ref_3mf, "r") as zref:
        ps = json.loads(zref.read("Metadata/project_settings.config").decode("utf-8"))

    ps["filament_colour"] = ["#1E4EA8", "#FA4616"]
    ps["filament_type"] = ["PLA", "PLA"]
    ps["wall_loops"] = "3"
    ps["sparse_infill_density"] = "15%"
    ps["sparse_infill_pattern"] = "gyroid"
    ps["enable_support"] = "0"
    proj_bytes = json.dumps(ps, indent=2).encode("utf-8")

    mesh_blocks = []
    comp_lines = []
    part_xml_blocks = []
    total_faces = 0

    for idx_p, (pname, ext_num, _, pob) in enumerate(parts, start=1):
        va, fa = extract_tri_mesh_arrays(pob)
        total_faces += len(fa)
        pindex = max(0, min(1, ext_num - 1))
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
    extra_res = ""
    extra_build = ""
    extra_obj_cfg = ""
    extra_inst_cfg = ""
    extra_asm_cfg = ""
    extra_cut_cfg = ""

    if bail_obj is not None:
        bail_mesh_id = len(parts) + 2
        bail_asm_id = len(parts) + 3
        vb, fb = extract_tri_mesh_arrays(bail_obj)
        mesh_blocks.append(mesh_xml_block(bail_mesh_id, "PinchLock_Bail", 1, vb, fb))
        bx, by = bail_offset_xy
        extra_res = f"""  <object id="{bail_asm_id}" name="HypeChain_PinchLock_Bail" type="model">
   <components>
    <component objectid="{bail_mesh_id}" transform="1 0 0 0 1 0 0 0 1 0 0 0"/>
   </components>
  </object>"""
        extra_build = f'\n  <item objectid="{bail_asm_id}" transform="1 0 0 0 1 0 0 0 1 {128 + bx:.2f} {128 + by:.2f} 0" printable="1"/>'
        extra_obj_cfg = f"""  <object id="{bail_asm_id}">
    <metadata key="name" value="HypeChain_PinchLock_Bail"/>
    <metadata key="extruder" value="2"/>
    <metadata face_count="{len(fb)}"/>
    <part id="{bail_mesh_id}" subtype="normal_part" uuid="{uuid.uuid4()}">
      <metadata key="name" value="PinchLock_Bail"/>
      <metadata key="extruder" value="2"/>
      <metadata key="matrix" value="1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1"/>
      <mesh_stat face_count="{len(fb)}" edges_fixed="0" degenerate_facets="0" facets_removed="0" facets_reversed="0" backwards_edges="0"/>
    </part>
  </object>"""
        extra_inst_cfg = f"""    <model_instance>
      <metadata key="object_id" value="{bail_asm_id}"/>
      <metadata key="instance_id" value="0"/>
      <metadata key="identify_id" value="200"/>
    </model_instance>"""
        extra_asm_cfg = f'\n   <assemble_item object_id="{bail_asm_id}" instance_id="0" transform="1 0 0 0 1 0 0 0 1 {bx:.2f} {by:.2f} 0" offset="0 0 0" />'
        extra_cut_cfg = f""" <object id="{bail_asm_id}">
  <cut_id id="0" check_sum="1" connectors_cnt="0"/>
 </object>"""

    model_xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" xmlns:BambuStudio="http://schemas.bambulab.com/package/2021">
 <metadata name="Application">BambuStudio-02.08.02.61</metadata>
 <metadata name="BambuStudio:3mfVersion">1</metadata>
 <metadata name="Title">{assembly_name}</metadata>
 <metadata name="Designer">@CosplayDad3D</metadata>
 <resources>
  <basematerials id="10">
   <base name="Slot1_Gator_Blue" displaycolor="#1E4EA8FF"/>
   <base name="Slot2_Gator_Orange" displaycolor="#FA4616FF"/>
  </basematerials>
{chr(10).join(mesh_blocks)}
  <object id="{asm_id}" name="{assembly_name}" type="model">
   <components>
{chr(10).join(comp_lines)}
   </components>
  </object>
{extra_res}
 </resources>
 <build>
  <item objectid="{asm_id}" transform="1 0 0 0 1 0 0 0 1 128 128 0" printable="1"/>{extra_build}
 </build>
</model>
"""

    settings_xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<config>
  <object id="{asm_id}">
    <metadata key="name" value="{assembly_name}"/>
    <metadata key="extruder" value="1"/>
    <metadata face_count="{total_faces}"/>
{chr(10).join(part_xml_blocks)}
  </object>
{extra_obj_cfg}
  <plate>
    <metadata key="plater_id" value="1"/>
    <metadata key="plater_name" value="{assembly_name}"/>
    <metadata key="locked" value="false"/>
    <metadata key="filament_map_mode" value="Auto For Flush"/>
    <model_instance>
      <metadata key="object_id" value="{asm_id}"/>
      <metadata key="instance_id" value="0"/>
      <metadata key="identify_id" value="100"/>
    </model_instance>
{extra_inst_cfg}
  </plate>
  <assemble>
   <assemble_item object_id="{asm_id}" instance_id="0" transform="1 0 0 0 1 0 0 0 1 0 0 0" offset="0 0 0" />{extra_asm_cfg}
  </assemble>
</config>
"""

    cut_xml = f"""<?xml version="1.0" encoding="utf-8"?>
<objects>
 <object id="{asm_id}">
  <cut_id id="0" check_sum="1" connectors_cnt="0"/>
 </object>
{extra_cut_cfg}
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


def build_smooth_cutter_prism(
    name: str,
    mask,
    x0: float,
    y0: float,
    px: float,
    z_bot: float,
    z_top: float,
    smooth_iters: int = 16,
):
    """
    Builds a 100% manifold 3D prism from `mask` with 16-pass Taubin XY boundary smoothing
    AND dissolves internal coplanar cap quads on `z_bot`/`z_top` so booleans add ZERO
    redundant flat grid triangles (`~350k` total tris instead of `1.94M`!).
    """
    import bpy
    import bmesh
    import numpy as np

    iy_arr, ix_arr = np.where(mask)
    if len(ix_arr) == 0:
        return None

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

    bnd_ids = sorted(bnd_neighbors.keys())
    for _ in range(smooth_iters):
        for lam in (0.42, -0.44):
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

    # Dissolve strictly flat interior cap edges (leaving all boundary & vertical wall edges untouched!)
    bm.edges.ensure_lookup_table()
    interior_cap_edges = [
        e for e in bm.edges
        if len(e.link_faces) == 2
        and abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-5
        and all(abs(f.normal.z) > 0.99 for f in e.link_faces)
    ]
    bmesh.ops.dissolve_limit(
        bm,
        angle_limit=math.radians(0.5),
        use_dissolve_boundaries=False,
        verts=[v for v in bm.verts if len(v.link_edges) == 4 and all(abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-5 for e in v.link_edges)],
        edges=interior_cap_edges,
    )
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    return obj


def run_inside_blender() -> None:
    import bpy
    import bmesh
    import numpy as np
    from build_hustle_link_v2 import apply_bool
    from batch_generate_hype_chain_words import clone_obj

    argv = sys.argv
    cfg_path = Path(argv[argv.index("--blender-cfg") + 1])
    cfg = json.loads(cfg_path.read_text(encoding="utf-8"))

    input_stl = Path(cfg["input_stl"])
    masks_npz = Path(cfg["masks_npz"])
    out_stl = Path(cfg["out_stl"])
    out_blend = Path(cfg["out_blend"])
    out_3mf = Path(cfg["out_3mf"])
    out_3mf_bail = Path(cfg["out_3mf_bail"])
    ref_3mf = Path(cfg["ref_3mf"])
    bail_stl = Path(cfg["bail_stl"])
    render_4view = Path(cfg["render_4view"])
    render_hero = Path(cfg["render_hero"])
    target_tris = int(cfg["target_tris"])

    d = np.load(masks_npz)
    orange_mask = d["orange_mask"]
    back_plug_mask = d["back_plug_mask"]
    x0 = float(d["x0"])
    y0 = float(d["y0"])
    px = float(d["px"])

    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.wm.stl_import(filepath=str(input_stl))
    pendant = bpy.context.selected_objects[0]
    pendant.name = "Gators_Pendant"

    # 1. Orient flat on build plate:
    #    X = X_old
    #    Y = Z_old
    #    Z = 7.95 - Y_old  (shifts Z_raw = 8.95 - Y_old down by 1.00 mm so pillowed back trims cleanly at Z=0!)
    n_v = len(pendant.data.vertices)
    co = np.empty(n_v * 3, dtype=np.float32)
    pendant.data.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    new_co = np.empty_like(co)
    new_co[:, 0] = co[:, 0]
    new_co[:, 1] = co[:, 2]
    new_co[:, 2] = 7.95 - co[:, 1]
    pendant.data.vertices.foreach_set("co", new_co.ravel())
    pendant.data.update()

    # 2. Union smooth internal backing plug [0.00, 4.20] mm (fills all Tripo back dimples & recessed loop back)
    #    and trim anything < Z=0.0000 mm so 100% of the back sits dead-flat at Z=0.0000 mm!
    print("[Gators3MF] Flattening backplate + top loop flush to Z = 0.0000 mm...")
    plug_obj = build_smooth_cutter_prism("BackPlug", back_plug_mask, x0, y0, px, z_bot=-0.50, z_top=4.15, smooth_iters=12)
    apply_bool(pendant, plug_obj, "UNION")

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 75.0, -10.0))
    trim_box = bpy.context.active_object
    trim_box.scale = (220.0, 220.0, 20.0)  # spans Z in [-20.0, 0.0]
    bpy.context.view_layer.objects.active = trim_box
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    apply_bool(pendant, trim_box, "DIFFERENCE")

    # 3. Clean decimation from ~2.0M tris -> ~280,000 crisp triangles BEFORE multi-part split
    cur_tris = len(pendant.data.polygons)
    if cur_tris > target_tris:
        ratio = target_tris / float(cur_tris)
        print(f"[Gators3MF] Decimating {cur_tris:,} -> ~{target_tris:,} tris (ratio={ratio:.4f})...")
        dec = pendant.modifiers.new(name="DecimateClean", type="DECIMATE")
        dec.decimate_type = "COLLAPSE"
        dec.ratio = ratio
        dec.use_collapse_triangulate = True
        bpy.context.view_layer.objects.active = pendant
        bpy.ops.object.modifier_apply(modifier=dec.name)

    # Center XY at (0, 0) and snap Z=0 vertices cleanly (also adjust x0, y0 by the exact same shift!)
    n_v2 = len(pendant.data.vertices)
    co2 = np.empty(n_v2 * 3, dtype=np.float32)
    pendant.data.vertices.foreach_get("co", co2)
    co2 = co2.reshape(-1, 3)
    cx = float(0.5 * (co2[:, 0].min() + co2[:, 0].max()))
    cy = float(0.5 * (co2[:, 1].min() + co2[:, 1].max()))
    co2[:, 0] -= cx
    co2[:, 1] -= cy
    co2[np.abs(co2[:, 2]) < 1e-3, 2] = 0.0
    pendant.data.vertices.foreach_set("co", co2.ravel())
    pendant.data.update()
    x0_c = x0 - cx
    y0_c = y0 - cy

    # Export clean single-piece decimated STL (`05_Final_STL_Under500k/Gators_Emblem_Pendant_v1.stl`)
    out_stl.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.object.select_all(action="DESELECT")
    pendant.select_set(True)
    bpy.context.view_layer.objects.active = pendant
    bpy.ops.wm.stl_export(filepath=str(out_stl), export_selected_objects=True)
    print(f"[Gators3MF] Exported decimated single-piece STL: {out_stl.name} ({len(pendant.data.polygons):,} tris)")

    # 4. Split into watertight 2-color CAD parts at Z_split = 4.20 mm!
    #    (Solid 4.20mm Gator Blue baseplate & back + 1.68mm+ Gator Orange relief above!)
    print("[Gators3MF] Performing C++ MANIFOLD 2-Color CAD split (Blue Slot 1 + Orange Slot 2)...")
    cut_orange = build_smooth_cutter_prism(
        "Cut_Gators_Orange", orange_mask, x0_c, y0_c, px, z_bot=4.20, z_top=24.0, smooth_iters=16
    )

    part_orange = clone_obj(pendant, "2_Gators_Relief_Orange")
    apply_bool(part_orange, cut_orange, "INTERSECT", keep_tool=True)

    part_blue = pendant
    part_blue.name = "1_Gators_Base_Blue"
    apply_bool(part_blue, cut_orange, "DIFFERENCE")

    print(
        f"[Gators3MF] Split complete: Blue={len(part_blue.data.polygons):,} tris, "
        f"Orange={len(part_orange.data.polygons):,} tris"
    )

    # Save working .blend file
    out_blend.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(out_blend))

    # 5. Export standalone native Bambu Studio .3mf (`MW_59.../06_Bambu_3MF_Profile/Gators_Emblem_Pendant_Profile.3mf`)
    parts_list = [
        ("1_Gators_Base_Blue", 1, "#1E4EA8FF", part_blue),
        ("2_Gators_Relief_Orange", 2, "#FA4616FF", part_orange),
    ]
    export_bambu_gators_3mf(
        "Gators_Emblem_Pendant",
        parts_list,
        out_3mf=out_3mf,
        ref_3mf=ref_3mf,
        bail_obj=None,
    )
    print(f"[Gators3MF] Saved standalone Bambu 3MF: {out_3mf}")

    # Also export Hype-Chain Bail companion .3mf if bail_stl exists
    if bail_stl.exists():
        bpy.ops.wm.stl_import(filepath=str(bail_stl))
        bail_src = bpy.context.selected_objects[0]
        bvs = np.array([[v.co.x, v.co.y, v.co.z] for v in bail_src.data.vertices])
        bcx = 0.5 * (bvs[:, 0].min() + bvs[:, 0].max())
        bcy = 0.5 * (bvs[:, 1].min() + bvs[:, 1].max())
        bz0 = bvs[:, 2].min()
        for v in bail_src.data.vertices:
            v.co.x -= bcx
            v.co.y -= bcy
            v.co.z -= bz0
        bail_src.data.update()
        export_bambu_gators_3mf(
            "Gators_Emblem_HypeChain_Pendant",
            parts_list,
            out_3mf=out_3mf_bail,
            ref_3mf=ref_3mf,
            bail_obj=bail_src,
            bail_offset_xy=(82.0, 52.0),
        )
        bpy.data.objects.remove(bail_src, do_unlink=True)
        print(f"[Gators3MF] Saved companion HypeChain + Bail 3MF: {out_3mf_bail}")

    # 6. Studio Verification Renders (Hero Front/3-4 + 4-View Sheet: Front, 3/4, Side, Back)!
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.film_transparent = False

    world = bpy.data.worlds.new("GatorsWorld")
    scene.world = world
    if world.node_tree:
        bg = world.node_tree.nodes.get("Background")
        if bg:
            bg.inputs[0].default_value = (0.92, 0.915, 0.90, 1.0)
            bg.inputs[1].default_value = 0.95

    def make_mat(name, rgba):
        m = bpy.data.materials.new(name)
        if m.node_tree:
            bs = m.node_tree.nodes.get("Principled BSDF")
            if bs:
                bs.inputs["Base Color"].default_value = rgba
                bs.inputs["Roughness"].default_value = 0.34
                if "Specular IOR Level" in bs.inputs:
                    bs.inputs["Specular IOR Level"].default_value = 0.45
        return m

    # sRGB (#1E4EA8 -> linear ~0.013, 0.076, 0.392; #FA4616 -> linear ~0.955, 0.061, 0.008)
    m_blue = make_mat("GatorBlue", (0.016, 0.082, 0.42, 1.0))
    m_orange = make_mat("GatorOrange", (0.94, 0.085, 0.012, 1.0))

    for ob, mat in ((part_blue, m_blue), (part_orange, m_orange)):
        ob.data.materials.clear()
        ob.data.materials.append(mat)
        for poly in ob.data.polygons:
            poly.material_index = 0

    for nm, en, rot in [
        ("Key", 2.8, (32, -22, 18)),
        ("Fill", 1.3, (52, 28, -32)),
        ("Rim", 1.4, (-35, 0, 175)),
    ]:
        ld = bpy.data.lights.new(nm, "SUN")
        ld.energy = en
        lo = bpy.data.objects.new(nm, ld)
        scene.collection.objects.link(lo)
        lo.rotation_euler = tuple(math.radians(a) for a in rot)

    cd = bpy.data.cameras.new("RenderCam")
    cd.type = "ORTHO"
    cm = bpy.data.objects.new("RenderCam", cd)
    scene.collection.objects.link(cm)
    scene.camera = cm

    # A) Hero Cover Render (1600x1600 clean front studio view)
    scene.render.resolution_x = 1600
    scene.render.resolution_y = 1600
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 95
    cd.ortho_scale = 172.0
    cm.location = (0.0, -18.0, 220.0)
    cm.rotation_euler = (math.radians(5.0), 0.0, 0.0)
    render_hero.parent.mkdir(parents=True, exist_ok=True)
    scene.render.filepath = str(render_hero)
    bpy.ops.render.render(write_still=True)

    # B) 4-View Verification Sheet (Front | 3/4 Angled | Side Profile | Solid Blue Back)
    def place_clone_pair(offset_xyz, rot_deg_xyz):
        rx, ry, rz = (math.radians(a) for a in rot_deg_xyz)
        created = []
        for src in (part_blue, part_orange):
            c = clone_obj(src, src.name + "_v")
            c.location = offset_xyz
            c.rotation_euler = (rx, ry, rz)
            created.append(c)
        return created

    # Move original pair to Panel 1 (Front), add Panel 2 (3/4), Panel 3 (Side), Panel 4 (Back)
    for ob in (part_blue, part_orange):
        ob.location = (-215.0, 0.0, 0.0)
    clones = []
    clones += place_clone_pair((-65.0, 0.0, 0.0), (18.0, -28.0, 8.0))
    clones += place_clone_pair((60.0, 0.0, 0.0), (0.0, -90.0, 0.0))  # exact side view matching ref image!
    clones += place_clone_pair((195.0, 0.0, 0.0), (0.0, 180.0, 0.0))  # flat solid blue back!

    scene.render.resolution_x = 2400
    scene.render.resolution_y = 850
    cd.ortho_scale = 560.0
    cm.location = (-10.0, 0.0, 250.0)
    cm.rotation_euler = (0.0, 0.0, 0.0)
    render_4view.parent.mkdir(parents=True, exist_ok=True)
    scene.render.filepath = str(render_4view)
    bpy.ops.render.render(write_still=True)
    print(f"[Gators3MF] Rendered {render_hero.name} and {render_4view.name}")


def run_outside_blender() -> int:
    from blender_auto_decimate import find_blender_exe
    from path_config import find_drive_root
    from mw_pipeline import MW_STAGE_FOLDERS

    parser = argparse.ArgumentParser(description="Build Gators Emblem Multi-Color Bambu .3mf")
    parser.add_argument("--input", type=str, default="")
    parser.add_argument("--target-tris", type=int, default=280000)
    args = parser.parse_args()

    drive_root = find_drive_root()
    mw_dir = drive_root / "04_MakerWorld_Models"
    proj_dir = mw_dir / "MW_59_Gators_Emblem_Pendant"
    for sf in MW_STAGE_FOLDERS:
        (proj_dir / sf).mkdir(parents=True, exist_ok=True)

    if args.input:
        input_stl = Path(args.input).resolve()
    else:
        cand_inbox = drive_root / "01_Inbox_Drop" / "gators emblem 3d model.stl"
        cand_raw = proj_dir / "03_Tripo_Raw_90MB" / "gators emblem 3d model.stl"
        input_stl = cand_inbox if cand_inbox.exists() else cand_raw

    if not input_stl.exists():
        raise FileNotFoundError(f"Could not find input STL: {input_stl}")

    bail_dir = mw_dir / "Hype_Chain_Bail"
    ref_3mf = bail_dir / "hype_chain2.3mf"
    bail_stl = bail_dir / "HypeChain_Green_Bail_PinchLock_v1.stl"

    out_stl = proj_dir / "05_Final_STL_Under500k" / "Gators_Emblem_Pendant_v1.stl"
    out_blend = proj_dir / "04_Blender_Working" / "Gators_Emblem_Pendant_MultiColor.blend"
    out_3mf = proj_dir / "06_Bambu_3MF_Profile" / "Gators_Emblem_Pendant_Profile.3mf"
    out_3mf_bail = bail_dir / "Gators_Pendant_And_Bail_MultiColor.3mf"
    render_hero = proj_dir / "07_Real_Print_Photos" / "01_Gators_Emblem_Pendant_MultiColor_Render.jpg"
    render_4view = proj_dir / "07_Real_Print_Photos" / "02_Gators_Emblem_4View_Verification.jpg"

    blender_exe = find_blender_exe()
    with tempfile.TemporaryDirectory() as td:
        tdir = Path(td)
        masks_npz = tdir / "gators_masks.npz"
        compute_exact_2color_masks(input_stl, masks_npz)

        cfg = {
            "input_stl": str(input_stl),
            "masks_npz": str(masks_npz),
            "out_stl": str(out_stl),
            "out_blend": str(out_blend),
            "out_3mf": str(out_3mf),
            "out_3mf_bail": str(out_3mf_bail),
            "ref_3mf": str(ref_3mf),
            "bail_stl": str(bail_stl),
            "render_hero": str(render_hero),
            "render_4view": str(render_4view),
            "target_tris": args.target_tris,
        }
        cfg_path = tdir / "gators_cfg.json"
        cfg_path.write_text(json.dumps(cfg, indent=2), encoding="utf-8")

        cmd = [
            blender_exe,
            "-b",
            "--factory-startup",
            "--python",
            str(Path(__file__).resolve()),
            "--",
            "--blender-cfg",
            str(cfg_path),
        ]
        print(f"[Gators3MF] Launching Headless Blender: {blender_exe}")
        subprocess.run(cmd, check=True)

        # Verify BOTH .3mf files directly via Bambu Studio CLI!
        if BAMBU_EXE.exists():
            for idx, fp in enumerate([out_3mf, out_3mf_bail]):
                if not fp.exists():
                    continue
                v_out = tdir / f"bambu_verified_{idx}.3mf"
                chk = subprocess.run(
                    [str(BAMBU_EXE), "--export-3mf", str(v_out), str(fp)],
                    capture_output=True,
                    text=True,
                )
                if chk.returncode != 0 or not v_out.exists():
                    print(f"ERROR: Bambu Studio CLI failed on {fp.name}: {chk.returncode}\n{chk.stderr}")
                    return 2
                with zipfile.ZipFile(v_out, "r") as zv:
                    ms = zv.read("Metadata/model_settings.config").decode("utf-8")
                    has_e1 = 'key="extruder" value="1"' in ms
                    has_e2 = 'key="extruder" value="2"' in ms
                    print(
                        f"[Bambu CLI Verified] {fp.name} ({fp.stat().st_size / (1024*1024):.2f} MB) -> "
                        f"returncode=0, extruder_1={has_e1}, extruder_2={has_e2}"
                    )

    return 0


if __name__ == "__main__":
    if "--blender-cfg" in sys.argv:
        run_inside_blender()
    else:
        sys.exit(run_outside_blender())
