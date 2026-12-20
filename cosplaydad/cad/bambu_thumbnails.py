#!/usr/bin/env python3
"""
Render crisp shaded 3D isometric-top Bambu Studio build-plate thumbnails
directly from watertight STLs and inject them into .3mf Metadata/plate_N.png
(512x512) & plate_N_small.png (128x128) while keeping all XML/config/model
entries 100% intact.
"""
import io
import os
import shutil
import zipfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import trimesh
from cosplaydad.config import find_drive_root

BASE = find_drive_root() / "04_MakerWorld_Models"


def render_bambu_plate_png(
    stl_specs: list[tuple[Path, tuple[float, float], tuple[int, int, int]]],
    bed_mm: float = 256.0,
    size: int = 512,
    elev_deg: float = 52.0,
    azim_deg: float = -35.0,
) -> Image.Image:
    """
    Render a clean Bambu-Studio-style shaded build plate thumbnail (512x512 RGBA).
    stl_specs: list of (stl_path, (cx_mm, cy_mm), base_rgb)
    """
    img = Image.new("RGBA", (size, size), (24, 28, 34, 255))
    draw = ImageDraw.Draw(img)

    # Isometric projection helper: bed centered at (0,0,0), X/Y in [-bed/2, +bed/2]
    elev = np.deg2rad(elev_deg)
    azim = np.deg2rad(azim_deg)
    ca, sa = np.cos(azim), np.sin(azim)
    ce, se = np.cos(elev), np.sin(elev)

    # Camera axes: right (u), up (v), view_dir (w pointing toward viewer)
    # Rotate around Z by azim, then tilt by elev
    def project(pts: np.ndarray):
        # pts: (N, 3) centered at bed center
        x, y, z = pts[:, 0], pts[:, 1], pts[:, 2]
        xr = x * ca - y * sa
        yr = x * sa + y * ca
        # Screen u = xr, screen v = -(yr * se + z * ce) [Wait: higher z -> up (-v)]
        u = xr
        v = -(yr * se + z * ce)
        depth = -yr * ce + z * se  # closer to camera = larger depth
        return u, v, depth

    # Fit entire bed diamond + vertical headroom cleanly inside size x size
    half = bed_mm / 2.0
    bed_corners = np.array([
        [-half, -half, 0.0],
        [ half, -half, 0.0],
        [ half,  half, 0.0],
        [-half,  half, 0.0],
    ])
    cu, cv, _ = project(bed_corners)
    span_u = max(cu.max() - cu.min(), 1.0)
    scale = (size * 0.80) / span_u
    cx_px = size * 0.50
    cy_px = size * 0.60  # shift bed slightly down to leave headroom for tall models

    def to_px(u, v):
        return (cx_px + u * scale, cy_px + v * scale)

    # Draw dark charcoal build plate surface + subtle Bambu PEI grid
    poly = [to_px(cu[i], cv[i]) for i in range(4)]
    draw.polygon(poly, fill=(38, 43, 52, 255), outline=(82, 92, 108, 255))

    # Grid lines every 32mm (or 30mm for A1 Mini)
    step = 30.0 if bed_mm <= 185 else 32.0
    vals = np.arange(-half + step, half, step)
    for g in vals:
        p1 = np.array([[g, -half, 0.0], [g, half, 0.0]])
        u1, v1, _ = project(p1)
        draw.line([to_px(u1[0], v1[0]), to_px(u1[1], v1[1])], fill=(50, 56, 68, 255), width=1)
        p2 = np.array([[-half, g, 0.0], [half, g, 0.0]])
        u2, v2, _ = project(p2)
        draw.line([to_px(u2[0], v2[0]), to_px(u2[1], v2[1])], fill=(50, 56, 68, 255), width=1)

    # Front edge accent line (Bambu green indicator strip at front of bed)
    front = np.array([[-half * 0.4, -half, 0.0], [half * 0.4, -half, 0.0]])
    fu, fv, _ = project(front)
    draw.line([to_px(fu[0], fv[0]), to_px(fu[1], fv[1])], fill=(0, 174, 66, 255), width=3)

    # Supersampled 2x z-buffer for crisp anti-aliased shaded 3D geometry
    ss = 2
    W = size * ss
    H = size * ss
    zbuf = np.full((H, W), -1e9, dtype=np.float32)
    cbuf = np.zeros((H, W, 4), dtype=np.uint8)

    # Directional studio key + fill lights (in world coords)
    l1 = np.array([-0.45, -0.55, 0.70], dtype=np.float32)
    l1 /= np.linalg.norm(l1)
    l2 = np.array([0.60, 0.35, 0.55], dtype=np.float32)
    l2 /= np.linalg.norm(l2)

    for stl_path, (off_x, off_y), base_rgb in stl_specs:
        m = trimesh.load(str(stl_path), force="mesh")
        verts = np.asarray(m.vertices, dtype=np.float32)
        faces = np.asarray(m.faces, dtype=np.int32)

        # Center XY on (off_x, off_y) and sit bottom Z=0
        bmin = verts.min(axis=0)
        bmax = verts.max(axis=0)
        v_centered = verts.copy()
        v_centered[:, 0] -= (bmin[0] + bmax[0]) * 0.5 - off_x
        v_centered[:, 1] -= (bmin[1] + bmax[1]) * 0.5 - off_y
        v_centered[:, 2] -= bmin[2]

        # Sample dense surface points + triangle centers for super-fast watertight raster
        # Compute face normals and centroids + vertices
        v0 = v_centered[faces[:, 0]]
        v1 = v_centered[faces[:, 1]]
        v2 = v_centered[faces[:, 2]]
        e1 = v1 - v0
        e2 = v2 - v0
        fn = np.cross(e1, e2)
        fn_len = np.linalg.norm(fn, axis=1, keepdims=True) + 1e-8
        fn /= fn_len

        # Sample 3 points per triangle (centroid + 2 edge midpoints) plus vertices for solid coverage
        pts_list = [
            (v0 + v1 + v2) / 3.0,
            (v0 + v1) * 0.5,
            (v1 + v2) * 0.5,
            (v2 + v0) * 0.5,
            v0,
        ]
        pts = np.concatenate(pts_list, axis=0)
        nrm = np.tile(fn, (len(pts_list), 1))

        # Project
        u, v, d = project(pts)
        px = np.round((cx_px + u * scale) * ss).astype(np.int32)
        py = np.round((cy_px + v * scale) * ss).astype(np.int32)

        valid = (px >= 1) & (px < W - 1) & (py >= 1) & (py < H - 1)
        px, py, d, nrm = px[valid], py[valid], d[valid], nrm[valid]

        # Shade (Lambert + subtle rim/ambient + slight height gradient)
        diff1 = np.clip((nrm * l1).sum(axis=1), 0.0, 1.0)
        diff2 = np.clip((nrm * l2).sum(axis=1), 0.0, 1.0)
        shade = np.clip(0.30 + 0.62 * diff1 + 0.25 * diff2, 0.18, 1.12)

        # Sort back-to-front so painter's algorithm cleanly fills z-buffer
        order = np.argsort(d)
        px, py, d, shade = px[order], py[order], d[order], shade[order]

        r = np.clip(base_rgb[0] * shade, 0, 255).astype(np.uint8)
        g = np.clip(base_rgb[1] * shade, 0, 255).astype(np.uint8)
        b = np.clip(base_rgb[2] * shade, 0, 255).astype(np.uint8)

        # Splat 3x3 cross (5 pixels) to ensure zero pinhole gaps at 2x supersample
        for dx, dy in [(0, 0), (-1, 0), (1, 0), (0, -1), (0, 1)]:
            qx = px + dx
            qy = py + dy
            better = d > zbuf[qy, qx]
            if np.any(better):
                zbuf[qy[better], qx[better]] = d[better]
                cbuf[qy[better], qx[better], 0] = r[better]
                cbuf[qy[better], qx[better], 1] = g[better]
                cbuf[qy[better], qx[better], 2] = b[better]
                cbuf[qy[better], qx[better], 3] = 255

        # Subtle contact shadow on bed right underneath model footprint
        shadow_pts = v_centered[faces[:, 0]].copy()
        shadow_pts[:, 2] = 0.0
        su, sv, _ = project(shadow_pts[::3])
        spx = np.round((cx_px + su * scale)).astype(np.int32)
        spy = np.round((cy_px + sv * scale)).astype(np.int32)
        svalid = (spx >= 0) & (spx < size) & (spy >= 0) & (spy < size)
        sh_layer = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        sh_arr = np.zeros((size, size, 4), dtype=np.uint8)
        sh_arr[spy[svalid], spx[svalid]] = (10, 12, 16, 130)
        sh_layer = Image.fromarray(sh_arr, "RGBA").filter(ImageFilter.GaussianBlur(4))
        img = Image.alpha_composite(img, sh_layer)

    fg = Image.fromarray(cbuf, "RGBA").resize((size, size), Image.Resampling.LANCZOS)
    out = Image.alpha_composite(img, fg)
    return out


def inject_plates_into_3mf(threemf_path: Path, plate_images: dict[int, Image.Image], extra_sync_paths: list[Path] = ()):
    """Replace Metadata/plate_N.png & plate_N_small.png inside .3mf cleanly."""
    tmp_path = threemf_path.with_suffix(".3mf.tmp")
    png_bytes = {}
    for pnum, im in plate_images.items():
        b_full = io.BytesIO()
        im.save(b_full, "PNG", optimize=True)
        b_small = io.BytesIO()
        im.resize((128, 128), Image.Resampling.LANCZOS).save(b_small, "PNG", optimize=True)
        png_bytes[f"Metadata/plate_{pnum}.png"] = b_full.getvalue()
        png_bytes[f"Metadata/plate_{pnum}_small.png"] = b_small.getvalue()
        png_bytes[f"Metadata/plate_no_light_{pnum}.png"] = b_full.getvalue()
        png_bytes[f"Metadata/top_{pnum}.png"] = b_full.getvalue()

    written = set()
    with zipfile.ZipFile(threemf_path, "r") as zin, zipfile.ZipFile(tmp_path, "w", zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            if item.filename in png_bytes:
                zout.writestr(item.filename, png_bytes[item.filename])
                written.add(item.filename)
            else:
                zout.writestr(item, zin.read(item.filename))
        for k, v in png_bytes.items():
            if k not in written:
                zout.writestr(k, v)

    shutil.move(str(tmp_path), str(threemf_path))
    for sync_p in extra_sync_paths:
        if sync_p.parent.exists():
            shutil.copy2(threemf_path, sync_p)
    print(f"[3MF THUMBS OK] {threemf_path.name} ({len(plate_images)} plate(s))")


def main():
    # Bambu-signature clean light teal/silver clay tones for crisp contrast on dark bed
    BAMBU_TEAL = (62, 198, 148)
    BAMBU_IVORY = (224, 218, 206)
    BAMBU_CYAN = (96, 196, 232)
    BAMBU_GOLD = (228, 184, 108)
    BAMBU_SILVER = (188, 196, 208)

    # 1. MW_87 Sleepy Baby Otter (1 plate, 256x256 P2S)
    mw87 = BASE / "MW_87_Sleepy_Shelf_Edge_Baby_Otter"
    p87 = render_bambu_plate_png(
        [(mw87 / "05_Final_STL_Under500k/Sleepy_Shelf_Edge_Baby_Otter_Clean_mm.stl", (0.0, 0.0), BAMBU_IVORY)],
        bed_mm=256.0, elev_deg=42.0, azim_deg=-35.0,
    )
    inject_plates_into_3mf(
        mw87 / "06_Bambu_3MF_Profile/Sleepy_Shelf_Edge_Baby_Otter_Clean_mm.3mf",
        {1: p87},
        [mw87 / "MakerWorld_Ready/Sleepy_Shelf_Edge_Baby_Otter_Clean_mm.3mf"],
    )

    # 2. MW_88 Prowling Alert Baby Dragon (1 plate, 256x256 P2S)
    mw88 = BASE / "MW_88_Prowling_Alert_Baby_Dragon"
    p88 = render_bambu_plate_png(
        [(mw88 / "05_Final_STL_Under500k/Prowling_Alert_Baby_Dragon_Clean_mm.stl", (0.0, 0.0), BAMBU_IVORY)],
        bed_mm=256.0, elev_deg=38.0, azim_deg=-40.0,
    )
    inject_plates_into_3mf(
        mw88 / "06_Bambu_3MF_Profile/Prowling_Alert_Baby_Dragon_Clean_mm.3mf",
        {1: p88},
        [mw88 / "MakerWorld_Ready/Prowling_Alert_Baby_Dragon_Clean_mm.3mf"],
    )

    # 3. MW_92 Highland Cow & Fence (2-Plate A1 Mini 180x180 + 1-Plate P2S 256x256)
    mw92 = BASE / "MW_92_Standing_Highland_Cow_And_Wooden_Fence"
    stl_cow = mw92 / "05_Final_STL_Under500k/Part1_Standing_Highland_Cow_Clean_mm.stl"
    stl_fence = mw92 / "05_Final_STL_Under500k/Part2_Split_Rail_Wooden_Fence_Pasture_Base_Clean_mm.stl"
    p92_1 = render_bambu_plate_png([(stl_cow, (0.0, 0.0), BAMBU_GOLD)], bed_mm=180.0, elev_deg=36.0, azim_deg=-32.0)
    p92_2 = render_bambu_plate_png([(stl_fence, (0.0, 0.0), BAMBU_TEAL)], bed_mm=180.0, elev_deg=40.0, azim_deg=-30.0)
    inject_plates_into_3mf(
        mw92 / "06_Bambu_3MF_Profile/Standing_Highland_Cow_And_Wooden_Fence_2Plate_A1Mini.3mf",
        {1: p92_1, 2: p92_2},
        [mw92 / "MakerWorld_Ready/Standing_Highland_Cow_And_Wooden_Fence_2Plate_A1Mini.3mf"],
    )
    p92_kit = render_bambu_plate_png(
        [(stl_cow, (0.0, 52.0), BAMBU_GOLD), (stl_fence, (0.0, -48.0), BAMBU_TEAL)],
        bed_mm=256.0, elev_deg=42.0, azim_deg=-30.0,
    )
    inject_plates_into_3mf(
        mw92 / "06_Bambu_3MF_Profile/Standing_Highland_Cow_And_Wooden_Fence_Kit.3mf",
        {1: p92_kit},
        [mw92 / "MakerWorld_Ready/Standing_Highland_Cow_And_Wooden_Fence_Kit.3mf"],
    )

    # 4. MW_01 EmberCore Mage Filigree Bracer (4-Plate P2S 256x256)
    mw01 = BASE / "MW_01_EmberCore_Mage_Filigree_Bracer"
    s1 = mw01 / "05_Final_STL_Under500k/EmberCore_Mage_Filigree_Bracer_StrapSlots_mm.stl"
    s2 = mw01 / "05_Final_STL_Under500k/EmberCore_Mage_Filigree_Bracer_LED_2_Diffuser_0p8mm.stl"
    s3a = mw01 / "05_Final_STL_Under500k/EmberCore_Mage_Filigree_Bracer_LED_3A_Backplate_SleeveWire_mm.stl"
    s3b = mw01 / "05_Final_STL_Under500k/EmberCore_Mage_Filigree_Bracer_LED_3B_Backplate_OnboardBattery_mm.stl"
    s4 = mw01 / "05_Final_STL_Under500k/EmberCore_Mage_Filigree_Bracer_Clean_mm.stl"
    p01_1 = render_bambu_plate_png([(s1, (0.0, 0.0), BAMBU_SILVER)], bed_mm=256.0, elev_deg=26.0, azim_deg=-25.0)
    p01_2 = render_bambu_plate_png([(s2, (0.0, 0.0), BAMBU_CYAN)], bed_mm=256.0, elev_deg=28.0, azim_deg=-25.0)
    p01_3 = render_bambu_plate_png([(s3a, (-52.0, 0.0), BAMBU_GOLD), (s3b, (52.0, 0.0), BAMBU_TEAL)], bed_mm=256.0, elev_deg=28.0, azim_deg=-25.0)
    p01_4 = render_bambu_plate_png([(s4, (0.0, 0.0), BAMBU_SILVER)], bed_mm=256.0, elev_deg=26.0, azim_deg=-25.0)
    inject_plates_into_3mf(
        mw01 / "06_Bambu_3MF_Profile/EmberCore_Mage_Filigree_Bracer_4Plate_P2S.3mf",
        {1: p01_1, 2: p01_2, 3: p01_3, 4: p01_4},
        [mw01 / "MakerWorld_Ready/EmberCore_Mage_Filigree_Bracer_4Plate_P2S.3mf"],
    )


if __name__ == "__main__":
    main()
