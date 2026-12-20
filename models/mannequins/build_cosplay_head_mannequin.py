#!/usr/bin/env python3
"""
Build Canonical 50th-Percentile Adult Cosplay Head Mannequin (`Adult_Cosplay_Head_Mannequin_mm.stl`)
====================================================================================================
Generates a closed, watertight 2-manifold millimeter-accurate anthropometric reference head, jaw, ears & neck
(ANSUR-II adult male/unisex cosplay fit standard) for headless mask/visor/helmet fit verification and renders.

Canonical Coordinate System:
  - X = 0.0 mm : Facial sagittal midline (-X = Wearer's RIGHT side, +X = Wearer's LEFT side)
  - Z = 84.0 mm: Horizontal pupil / eye-center plane (+Z = Up toward crown, -Z = Down toward chin/neck)
  - -Y         : Anterior (front of face: nose tip Y ~ -26 mm, chin tip Y ~ -11 mm, anterior throat Y ~ +36 mm)
  - +Y         : Posterior (ears Y = +64..+93 mm, occiput Y ~ +182 mm, posterior nape Y ~ +142 mm)

Key Anthropometric Landmarks:
  - Bi-temporal / Above-Ear Head Width    : 152.0 mm (X = -76.0 .. +76.0 mm; outer ear rims reach +-85.5 mm)
  - Bi-zygomatic Cheekbone Width          : 144.0 mm (X = -72.0 .. +72.0 mm)
  - Head Length (Glabella to Occiput)     : 192.0 mm (Y = -10.0 .. +182.0 mm)
  - Total Head Height (Menton to Vertex)  : 244.0 mm (Menton Z = -36.0 mm to Vertex Z = +208.0 mm)
  - Chin-to-Pupil Vertical Height         : 120.0 mm (Menton Z = -36.0 mm to Pupil Z = +84.0 mm)
  - Interpupillary Distance (IPD)         : 64.0 mm  (Pupils at X = +-32.0 mm, Z = 84.0 mm, Y = +2.0 mm)
  - Human Pinnae (Ears)                   : |X| = 74..86 mm, Y = +64..+93 mm, Z = +42..+105 mm
"""

from __future__ import annotations

import cosplaydad  # noqa: F401 — enables cosplaydad.* & legacy compat imports

import json
import math
from pathlib import Path
import struct
import subprocess
import sys

import numpy as np

SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parent
OUT_STL = REPO_ROOT / "assets" / "mannequins" / "Adult_Cosplay_Head_Mannequin_mm.stl"
BLENDER_EXE = Path(r"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe")


def run_inside_blender() -> None:
    import bmesh
    import bpy

    argv = sys.argv
    cfg = json.loads(argv[argv.index("--") + 1])
    sys.path.insert(0, cfg["scripts_dir"])
    from manifold_seal_utils import seal_object_watertight

    def gauss(x: np.ndarray, mu: float, sig: float) -> np.ndarray:
        return np.exp(-0.5 * ((x - mu) / sig) ** 2)

    def smoothstep(t: np.ndarray) -> np.ndarray:
        c = np.clip(t, 0.0, 1.0)
        return c * c * (3.0 - 2.0 * c)

    Z_BOT = -75.0
    Z_TOP = 208.0
    NZ = 200
    NT = 256

    zs = np.linspace(Z_BOT, Z_TOP - 0.8, NZ)
    # theta = 0 is -Y (front face), +pi/2 is +X (left ear), -pi/2 is -X (right ear), +-pi is +Y (occiput)
    thetas = np.linspace(-math.pi, math.pi, NT, endpoint=False)
    TT, ZZ = np.meshgrid(thetas, zs)
    st = np.sin(TT)
    ct = np.cos(TT)

    # Smooth crown dome cap above Z = 126 mm
    t_cap = np.clip((ZZ - 126.0) / (Z_TOP - 126.0), 0.0, 0.9995)
    cap_scale = np.where(ZZ > 126.0, np.sqrt(1.0 - t_cap * t_cap), 1.0)

    # Separate front (-Y) vs back (+Y) transitions so the front has a crisp submental chin-to-throat shelf at Z=-36
    # while the back of the neck sweeps smoothly and gradually up into the occiput from Z=-40 to Z=+85!
    w_jaw_front = smoothstep((ZZ - (-42.0)) / 15.0)     # crisp submental chin shelf around Z = -36..-27!
    w_skull_back = smoothstep((ZZ - (-32.0)) / 108.0)   # gradual natural nape-to-occiput curve (ZERO back chin ledge!)
    w_width = smoothstep((ZZ - (-40.0)) / 52.0)

    # Neck centered rearward under spine (Y_neck = +89 mm, radius ~52 mm -> front throat at Y=+37, back nape at Y=+141)
    y_throat_front = 37.0
    # Anterior facial plane before nose/chin relief: sweeps from Y = -7 mm at chin (Z=-34) to Y = -8 mm at brow (Z=100)
    y_face_front_reach = 89.0 - (-8.0)  # 97 mm forward from spine axis Y=89!
    chin_tuck = 1.0 - 0.06 * smoothstep((40.0 - ZZ) / 70.0)
    front_y_head = 89.0 - (97.0 * chin_tuck) * cap_scale
    front_y = y_throat_front * (1.0 - w_jaw_front) + front_y_head * w_jaw_front

    # Posterior profile: nape at Y = +140 mm sweeping smoothly out to rounded occiput Y = +182 mm at Z = +108 mm!
    occ_bulge = 1.0 + 0.08 * gauss(ZZ, 112.0, 38.0)
    back_y_head = 89.0 + (88.0 * occ_bulge) * cap_scale
    back_y = (89.0 + 51.0 * cap_scale) * (1.0 - w_skull_back) + back_y_head * w_skull_back

    # Lateral half-width rx(z, theta):
    # Neck half-width = 51 mm; Chin tapers to ~34 mm at front (ct=1, Z=-34), widening along mandible to 72 mm at zygoma & 76 mm at parietal/temple!
    jaw_narrow = 1.0 - 0.36 * np.clip(ct, 0.0, 1.0) * smoothstep((42.0 - ZZ) / 72.0)
    rx_head = (60.0 + 16.0 * smoothstep((ZZ - (-15.0)) / 85.0)) * jaw_narrow * cap_scale
    rx = 51.0 * (1.0 - w_width) + rx_head * w_width

    # Blend front_y (ct=+1) and back_y (ct=-1) smoothly around the head cylinder
    u_fb = 0.5 * (1.0 + ct)  # 1 at front (-Y), 0 at back (+Y)
    y_mid = 0.5 * (front_y + back_y)
    ry_half = 0.5 * (back_y - front_y)
    x_base = rx * st
    y_base = y_mid - ry_half * ct

    # Flatten lateral temples slightly
    temple_fossa = gauss(np.abs(TT), 1.05, 0.25) * gauss(ZZ, 98.0, 24.0)
    x_base -= np.sign(st) * 2.0 * temple_fossa

    # Detailed Anterior Facial Anatomy (ct > 0)
    w_front = smoothstep((ct - 0.08) / 0.35) * w_jaw_front
    ax = np.abs(x_base)

    # (a) Supraorbital Brow Ridge (Z ~ 100 mm)
    dy_brow = -3.6 * gauss(ZZ, 100.0, 6.5) * smoothstep(1.0 - (ax / 55.0) ** 2)

    # (b) Orbital Sockets + Eyeball Cornea Dome (Pupils at X=+-32, Z=84, Y~+2)
    orb_dist2 = ((ax - 32.0) / 19.5) ** 2 + ((ZZ - 83.5) / 13.0) ** 2
    eye_dist2 = ((ax - 32.0) / 10.5) ** 2 + ((ZZ - 84.0) / 8.5) ** 2
    dy_orbit = 8.2 * np.exp(-0.5 * orb_dist2) - 4.8 * np.exp(-0.5 * eye_dist2)

    # (c) Nose Bridge & Pronasale Tip (Z = 52 mm, projecting to Y ~ -26 mm!)
    nose_hw = 8.5 + 8.8 * smoothstep((86.0 - ZZ) / 38.0)
    w_nose_up = smoothstep((ZZ - 40.0) / 9.0)
    w_nose_dn = smoothstep((98.0 - ZZ) / 13.0)
    nose_proj = (2.8 + 17.5 * smoothstep((88.0 - ZZ) / 36.0)) * w_nose_up * w_nose_dn
    nasion_notch = 2.4 * gauss(ZZ, 90.0, 5.5) * gauss(ax, 0.0, 10.0)
    dy_nose = -nose_proj * np.exp(-0.5 * (ax / nose_hw) ** 2) + nasion_notch

    # (d) Zygoma Cheekbones + Sub-malar Hollow
    dy_zygoma = -3.8 * gauss(ax, 48.0, 14.0) * gauss(ZZ, 64.0, 11.5)
    dy_submalar = 2.6 * gauss(ax, 44.0, 13.0) * gauss(ZZ, 30.0, 15.0)

    # (e) Upper/Lower Lips (Z = 14..28 mm) + Labiomental Chin Groove (Z = -4 mm) + Prominent Chin Boss (Z = -24..-35 mm)!
    dy_lips = -5.2 * gauss(ZZ, 25.0, 5.5) * gauss(ax, 0.0, 19.0) - 4.4 * gauss(ZZ, 13.0, 5.0) * gauss(ax, 0.0, 18.0)
    dy_chin = 3.2 * gauss(ZZ, -1.0, 5.5) * gauss(ax, 0.0, 17.0) - 6.8 * gauss(ZZ, -24.0, 10.5) * gauss(ax, 0.0, 19.0)

    # (f) Crisp Gonial Jawline Ridge running from Chin (Y=-10, Z=-34) back to Gonion (|X|=58, Y=+52, Z=+6)
    w_gonion = gauss(ZZ - (-30.0 + 0.62 * np.clip(y_base + 10.0, 0.0, 68.0)), 0.0, 9.0) * smoothstep((62.0 - y_base) / 18.0) * smoothstep((y_base - (-5.0)) / 15.0)
    dx_jaw = np.sign(st) * 3.2 * w_gonion * smoothstep((ax - 22.0) / 20.0)

    y_final = y_base + w_front * (dy_brow + dy_orbit + dy_nose + dy_zygoma + dy_submalar + dy_lips + dy_chin)
    x_final = x_base + dx_jaw

    bpy.ops.wm.read_factory_settings(use_empty=True)
    bm = bmesh.new()
    v_bot = bm.verts.new((0.0, 89.0, float(Z_BOT)))
    rings = []
    for iz in range(NZ):
        zv = float(zs[iz])
        rings.append([bm.verts.new((float(x_final[iz, it]), float(y_final[iz, it]), zv)) for it in range(NT)])
    v_top = bm.verts.new((0.0, 88.0, float(Z_TOP)))

    for it in range(NT):
        it_next = (it + 1) % NT
        bm.faces.new([v_bot, rings[0][it_next], rings[0][it]])
    for iz in range(NZ - 1):
        r0, r1 = rings[iz], rings[iz + 1]
        for it in range(NT):
            it_next = (it + 1) % NT
            bm.faces.new([r0[it], r0[it_next], r1[it_next], r1[it]])
    r_last = rings[-1]
    for it in range(NT):
        it_next = (it + 1) % NT
        bm.faces.new([r_last[it], r_last[it_next], v_top])

    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    if bm.calc_volume(signed=True) < 0.0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces[:])

    me = bpy.data.meshes.new("HeadBase")
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new("HeadBase", me)
    bpy.context.collection.objects.link(obj)
    seal_object_watertight(obj)

    head_tmp = Path(cfg["head_tmp_stl"])
    head_tmp.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.wm.stl_export(filepath=str(head_tmp), export_selected_objects=True, ascii_format=False)


def build_anatomical_ear_manifold(side_sgn: float):
    """
    Builds a smooth, closed 2-manifold 3D Human Pinna (Ear) (`Z = 43..105 mm, Y = 64..93 mm, |X| = 70..85.5 mm`)
    using `manifold3d` primitives (tilted `8°` backward, splayed `15°` outward, with recessed concha bowl!).
    """
    import manifold3d as m3d

    # Base ear disc centered at local origin: width (X) = 11 mm, depth (Y) = 30 mm, height (Z) = 62 mm
    outer = m3d.Manifold.sphere(1.0, 48).scale([6.2, 15.0, 31.0])
    # Narrow lower earlobe slightly by intersecting/blending or sculpting concha hollow on the lateral face
    concha = m3d.Manifold.sphere(1.0, 36).scale([4.5, 8.8, 17.5]).translate([side_sgn * 3.6, -1.5, 1.0])
    ear = outer - concha
    # Splay rear helix outward by 15 deg around Z and tilt top backward by 9 deg around X
    ear = ear.rotate([-9.0, 0.0, -side_sgn * 15.0]).translate([side_sgn * 75.5, 78.5, 74.0])
    return ear


def main() -> None:
    if "--" in sys.argv:
        run_inside_blender()
        return

    import manifold3d as m3d
    sys.path.insert(0, str(SCRIPT_DIR))
    from manifold_seal_utils import audit_stl_watertight

    head_tmp = OUT_STL.with_suffix(".base_tmp.stl")
    cfg = {"scripts_dir": str(SCRIPT_DIR), "head_tmp_stl": str(head_tmp)}
    subprocess.run(
        [str(BLENDER_EXE), "--background", "--factory-startup", "--python", str(Path(__file__).resolve()), "--", json.dumps(cfg)],
        check=True,
    )

    # Read head_tmp and fuse Left & Right 3D Human Ears via `manifold3d`!
    raw = head_tmp.read_bytes()
    n_tri = struct.unpack("<I", raw[80:84])[0]
    dt = np.dtype([("n", "<3f4"), ("v", "<9f4"), ("a", "<u2")])
    arr = np.frombuffer(raw, dtype=dt, offset=84, count=n_tri)
    v_all = arr["v"].reshape(-1, 3)
    vq = np.round(v_all.astype(np.float64) * 100000.0).astype(np.int64)
    _, idx_f, inv = np.unique(vq, axis=0, return_index=True, return_inverse=True)
    m_head = m3d.Manifold(m3d.Mesh(vert_properties=v_all[idx_f].astype(np.float32), tri_verts=inv.reshape(-1, 3).astype(np.uint32)))
    head_tmp.unlink(missing_ok=True)

    m_full = m_head + build_anatomical_ear_manifold(-1.0) + build_anatomical_ear_manifold(+1.0)
    om = m_full.to_mesh()
    verts = np.asarray(om.vert_properties[:, :3], dtype=np.float32)
    faces = np.asarray(om.tri_verts, dtype=np.uint32)
    vq2 = np.round(verts.astype(np.float64) * 10000.0).astype(np.int64)
    _, idx2, inv2 = np.unique(vq2, axis=0, return_index=True, return_inverse=True)
    verts = verts[idx2]
    faces = inv2[faces].astype(np.uint32)
    keep = (faces[:, 0] != faces[:, 1]) & (faces[:, 1] != faces[:, 2]) & (faces[:, 2] != faces[:, 0])
    faces = faces[keep]

    v0, v1, v2 = verts[faces[:, 0]], verts[faces[:, 1]], verts[faces[:, 2]]
    fn = np.cross(v1 - v0, v2 - v0)
    fn /= np.maximum(np.linalg.norm(fn, axis=1, keepdims=True), 1e-12)
    out = np.zeros(len(faces), dtype=np.dtype([("n", "<3f4"), ("v0", "<3f4"), ("v1", "<3f4"), ("v2", "<3f4"), ("a", "<u2")]))
    out["n"], out["v0"], out["v1"], out["v2"] = fn, v0, v1, v2
    with open(OUT_STL, "wb") as fp:
        fp.write(b"CosplayDad3D Adult Head Mannequin w/ Ears".ljust(80, b"\x00"))
        fp.write(struct.pack("<I", len(faces)))
        fp.write(out.tobytes())

    audit = audit_stl_watertight(OUT_STL)
    print("[Head Mannequin w/ Ears Audit]", audit)
    assert audit["is_closed_manifold"], f"Head mannequin failed manifold check: {audit}"


if __name__ == "__main__":
    main()
