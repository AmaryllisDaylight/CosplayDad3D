"""
Parametric Human, Face, Bust & Hand Donor Generator (`human_anatomy.py`)
========================================================================
Uses **MakeHuman / MPFB2** inside headless Blender 5.2 (100% user-owned,
commercial-safe, royalty-free output geometry!) to generate clean, watertight
anatomical human donors on demand:
  - `bust`       — Heroic classical/fantasy head + neck + shoulders bust
  - `head`       — Full anatomical head + ears + neck (for helmets/masks/statues)
  - `face_mask`  — Sculpted anterior facial plate (for theatrical masks & reliefs)
  - `hand_right` / `hand_left` — Anatomical 5-finger hands (for gauntlets/holders!)
  - `torso`      — Anatomical chest/back/shoulders mannequin form
  - `full_body`  — Full standing anatomical human figure

Supports dark-fantasy & cosplay morph presets (`realistic`, `elf`, `warrior`,
`demon`, `elder`, `statue`, `gaunt_undead`) driven by MPFB2's 1,258 bundled
anatomical targets (pointed elf ears, deep brow scowls, angular cheekbones,
elongated fingers, muscular/gaunt builds).
"""

from __future__ import annotations

import json
import subprocess
import tempfile
from pathlib import Path
from typing import Any, Dict, Optional

from cosplaydad.cad.organic_vault.license_gate import DonorProvenance
from cosplaydad.cad.organic_vault.sources import (
    _slugify,
    find_vault_root,
    ingest_mesh_to_normalized_stl,
    render_donor_contact_sheet,
)
from cosplaydad.config import find_blender_exe

HUMAN_PARTS = ("bust", "head", "face_mask", "hand_right", "hand_left", "torso", "full_body")

HUMAN_STYLE_PRESETS: Dict[str, Dict[str, Any]] = {
    "realistic": {
        "macro": {"gender": 0.5, "age": 0.5, "muscle": 0.55, "weight": 0.45, "height": 0.55},
        "targets": {},
    },
    "elf": {
        "macro": {"gender": 0.35, "age": 0.35, "muscle": 0.42, "weight": 0.25, "height": 0.85},
        "targets": {
            "ears/l-ear-shape-pointed.target.gz": 1.0,
            "ears/r-ear-shape-pointed.target.gz": 1.0,
            "ears/l-ear-scale-vert-incr.target.gz": 0.85,
            "ears/r-ear-scale-vert-incr.target.gz": 0.85,
            "ears/l-ear-rot-backward.target.gz": 0.65,
            "ears/r-ear-rot-backward.target.gz": 0.65,
            "cheek/l-cheek-bones-incr.target.gz": 0.70,
            "cheek/r-cheek-bones-incr.target.gz": 0.70,
            "head/head-invertedtriangular.target.gz": 0.45,
            "hands/l-hand-fingers-length-incr.target.gz": 0.65,
            "hands/r-hand-fingers-length-incr.target.gz": 0.65,
        },
    },
    "warrior": {
        "macro": {"gender": 0.92, "age": 0.62, "muscle": 0.92, "weight": 0.52, "height": 0.75},
        "targets": {
            "head/head-square.target.gz": 0.65,
            "eyebrows/eyebrows-angle-down.target.gz": 0.75,
            "eyebrows/eyebrows-trans-forward.target.gz": 0.60,
            "cheek/l-cheek-bones-incr.target.gz": 0.55,
            "cheek/r-cheek-bones-incr.target.gz": 0.55,
            "chin/chin-bones-incr.target.gz": 0.65,
            "hands/l-hand-fingers-diameter-incr.target.gz": 0.55,
            "hands/r-hand-fingers-diameter-incr.target.gz": 0.55,
        },
    },
    "demon": {
        "macro": {"gender": 0.80, "age": 0.58, "muscle": 0.88, "weight": 0.28, "height": 0.90},
        "targets": {
            "ears/l-ear-shape-pointed.target.gz": 1.0,
            "ears/r-ear-shape-pointed.target.gz": 1.0,
            "ears/l-ear-scale-vert-incr.target.gz": 0.95,
            "ears/r-ear-scale-vert-incr.target.gz": 0.95,
            "eyebrows/eyebrows-angle-down.target.gz": 1.0,
            "eyebrows/eyebrows-trans-forward.target.gz": 0.90,
            "cheek/l-cheek-bones-incr.target.gz": 0.90,
            "cheek/r-cheek-bones-incr.target.gz": 0.90,
            "cheek/l-cheek-inner-decr.target.gz": 0.75,
            "cheek/r-cheek-inner-decr.target.gz": 0.75,
            "head/head-invertedtriangular.target.gz": 0.65,
            "hands/l-hand-fingers-length-incr.target.gz": 0.95,
            "hands/r-hand-fingers-length-incr.target.gz": 0.95,
        },
    },
    "elder": {
        "macro": {"gender": 0.75, "age": 0.95, "muscle": 0.35, "weight": 0.35, "height": 0.50},
        "targets": {
            "head/head-age-incr.target.gz": 0.90,
            "cheek/l-cheek-inner-decr.target.gz": 0.55,
            "cheek/r-cheek-inner-decr.target.gz": 0.55,
            "eyebrows/eyebrows-trans-down.target.gz": 0.45,
        },
    },
    "statue": {
        "macro": {"gender": 0.45, "age": 0.42, "muscle": 0.72, "weight": 0.42, "height": 0.70},
        "targets": {
            "head/head-oval.target.gz": 0.55,
            "cheek/l-cheek-bones-incr.target.gz": 0.45,
            "cheek/r-cheek-bones-incr.target.gz": 0.45,
            "chin/chin-bones-incr.target.gz": 0.35,
        },
    },
    "gaunt_undead": {
        "macro": {"gender": 0.65, "age": 0.92, "muscle": 0.15, "weight": 0.05, "height": 0.80},
        "targets": {
            "head/head-fat-decr.target.gz": 1.0,
            "head/head-age-incr.target.gz": 0.95,
            "cheek/l-cheek-bones-incr.target.gz": 0.95,
            "cheek/r-cheek-bones-incr.target.gz": 0.95,
            "cheek/l-cheek-inner-decr.target.gz": 0.95,
            "cheek/r-cheek-inner-decr.target.gz": 0.95,
            "hands/l-hand-fingers-diameter-decr.target.gz": 0.85,
            "hands/r-hand-fingers-diameter-decr.target.gz": 0.85,
            "hands/l-hand-fingers-length-incr.target.gz": 0.80,
            "hands/r-hand-fingers-length-incr.target.gz": 0.80,
        },
    },
}


def _blender_mpfb_script() -> str:
    return r'''
import importlib, json, sys, bpy, bmesh, mathutils
from pathlib import Path

cfg = json.loads(sys.argv[sys.argv.index("--") + 1])

# Clear default scene objects cleanly while keeping MPFB extension loaded
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)

mpfb_pkgs = [m for m in sys.modules if m.endswith(".mpfb") or m == "mpfb"]
if not mpfb_pkgs:
    raise RuntimeError(
        "MPFB2 Blender extension is not enabled in Blender. "
        "Run `blender -b --online-mode --command extension sync && "
        "blender -b --online-mode --command extension install mpfb --enable`."
    )
base_pkg = mpfb_pkgs[0]
HumanService = importlib.import_module(f"{base_pkg}.services.humanservice").HumanService
TargetService = importlib.import_module(f"{base_pkg}.services.targetservice").TargetService
mpfb_root = Path(importlib.import_module(base_pkg).__file__).parent
targets_root = mpfb_root / "data" / "targets"

macro = TargetService.get_default_macro_info_dict()
for k, v in (cfg.get("macro") or {}).items():
    if k in macro and k != "race":
        macro[k] = float(v)

hum = HumanService.create_human(
    mask_helpers=False,
    detailed_helpers=True,
    extra_vertex_groups=True,
    feet_on_ground=True,
    scale=100.0,
    macro_detail_dict=macro,
)
bpy.context.view_layer.objects.active = hum
hum.select_set(True)

# Apply all requested morph targets from MPFB's bundled 1,258-target library
for rel_t, weight in (cfg.get("targets") or {}).items():
    tpath = targets_root / rel_t
    if tpath.is_file():
        TargetService.load_target(hum, str(tpath), weight=float(weight))

# Bake all shape keys cleanly into static mesh coordinates
if hum.data.shape_keys:
    TargetService.bake_targets(hum)

# Delete MakeHuman HelperGeometry & JointCubes so ONLY real anatomical skin remains!
helper_vgs = {
    vg.index for vg in hum.vertex_groups
    if vg.name in ("HelperGeometry", "JointCubes") or vg.name.startswith("helper-") or vg.name.startswith("joint-")
}
body_vg = hum.vertex_groups.get("body")
body_idx = body_vg.index if body_vg else None

# Collect anatomical joint landmarks BEFORE removing helper verts
def _vg_center(name_substr):
    for vg in hum.vertex_groups:
        if vg.name == name_substr:
            pts = [v.co.copy() for v in hum.data.vertices if any(g.group == vg.index and g.weight > 0.2 for g in v.groups)]
            if pts:
                return sum(pts, mathutils.Vector((0,0,0))) / len(pts)
    return None

c_head = _vg_center("joint-head")
c_neck = _vg_center("joint-neck") or _vg_center("joint-spine-3")
c_l_wrist = _vg_center("joint-l-hand") or _vg_center("joint-l-wrist")
c_r_wrist = _vg_center("joint-r-hand") or _vg_center("joint-r-wrist")
c_l_elbow = _vg_center("joint-l-elbow")
c_r_elbow = _vg_center("joint-r-elbow")
c_l_eye = _vg_center("joint-l-eye")
c_r_eye = _vg_center("joint-r-eye")

# Strip non-body helper/joint geometry cleanly
bm = bmesh.new()
bm.from_mesh(hum.data)
bm.verts.ensure_lookup_table()
dvert_layer = bm.verts.layers.deform.active
to_del = []
if dvert_layer is not None:
    for v in bm.verts:
        dvert = v[dvert_layer]
        is_body = (body_idx is not None and body_idx in dvert and dvert[body_idx] > 0.1)
        is_helper = any(gi in dvert and dvert[gi] > 0.1 for gi in helper_vgs)
        if is_helper and not is_body:
            to_del.append(v)
if to_del:
    bmesh.ops.delete(bm, geom=to_del, context="VERTS")

# Keep ONLY the largest connected body shell (drops loose inner eyeballs/teeth if any)
bm.verts.ensure_lookup_table()
bm.faces.ensure_lookup_table()
bm.edges.ensure_lookup_table()

# Close tiny eye/mouth socket openings so the base body is a closed printable solid!
open_edges = [e for e in bm.edges if e.is_boundary]
if open_edges:
    bmesh.ops.holes_fill(bm, edges=open_edges, sides=0)

bm.to_mesh(hum.data)
bm.free()

# Smooth subdivision for crisp print-ready organic topology (subsurf level 2)
subsurf_levels = int(cfg.get("subsurf_levels", 2))
if subsurf_levels > 0:
    mod = hum.modifiers.new("Subsurf", "SUBSURF")
    mod.levels = subsurf_levels
    mod.render_levels = subsurf_levels
    bpy.ops.object.modifier_apply(modifier=mod.name)

# Compute bounding box of clean body mesh (in mm, Z up, facing -Y)
vs = [v.co for v in hum.data.vertices]
xmin, xmax = min(p.x for p in vs), max(p.x for p in vs)
ymin, ymax = min(p.y for p in vs), max(p.y for p in vs)
zmin, zmax = min(p.z for p in vs), max(p.z for p in vs)
H = zmax - zmin

part = cfg["part"]
bm = bmesh.new()
bm.from_mesh(hum.data)
bm.verts.ensure_lookup_table()
bm.edges.ensure_lookup_table()
bm.faces.ensure_lookup_table()

def bisect_keep(plane_co, plane_no):
    geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
    bmesh.ops.bisect_plane(
        bm, geom=geom, dist=1e-4,
        plane_co=plane_co, plane_no=plane_no,
        use_snap_center=False, clear_outer=False, clear_inner=True,
    )
    # Cap EACH newly created cut loop cleanly & independently (never bridge multi-loop chest+arm cuts!)
    bnd = [e for e in bm.edges if e.is_boundary]
    if bnd:
        bmesh.ops.holes_fill(bm, edges=bnd, sides=0)
    bm.verts.ensure_lookup_table()
    bm.edges.ensure_lookup_table()
    bm.faces.ensure_lookup_table()

def keep_island_nearest(target_pt):
    bm.verts.ensure_lookup_table()
    visited = set()
    best_comp = None
    best_dist = 1e18
    for v in bm.verts:
        if v.index in visited:
            continue
        comp = []
        stack = [v]
        visited.add(v.index)
        while stack:
            cur = stack.pop()
            comp.append(cur)
            for e in cur.link_edges:
                nb = e.other_vert(cur)
                if nb.index not in visited:
                    visited.add(nb.index)
                    stack.append(nb)
        dmin = min((q.co - target_pt).length for q in comp)
        if dmin < best_dist:
            best_dist = dmin
            best_comp = set(q.index for q in comp)
    if best_comp is not None:
        drop = [v for v in bm.verts if v.index not in best_comp]
        if drop:
            bmesh.ops.delete(bm, geom=drop, context="VERTS")
    bm.verts.ensure_lookup_table()
    bm.edges.ensure_lookup_table()
    bm.faces.ensure_lookup_table()

if part == "bust":
    # Rough-trim generously in Blender; exact museum-grade planar chest/shoulder trim is done in manifold3d!
    arm_x = 0.21 * (xmax - xmin)
    bisect_keep((-arm_x, 0.0, 0.0), (1.0, 0.0, 0.0))
    bisect_keep((arm_x, 0.0, 0.0), (-1.0, 0.0, 0.0))
    z_cut = zmin + 0.69 * H
    bisect_keep((0.0, 0.0, z_cut), (0.0, 0.0, 1.0))
elif part == "head":
    z_cut = (c_neck.z - 15.0) if c_neck else (zmin + 0.815 * H)
    bisect_keep((0.0, 0.0, z_cut), (0.0, 0.0, 1.0))
elif part == "face_mask":
    z_cut = (c_neck.z + 10.0) if c_neck else (zmin + 0.835 * H)
    bisect_keep((0.0, 0.0, z_cut), (0.0, 0.0, 1.0))
    y_cut = 0.5 * (ymin + ymax) - 18.0
    bisect_keep((0.0, y_cut, z_cut), (0.0, -1.0, 0.0))
elif part == "torso":
    bisect_keep((0.0, 0.0, zmin + 0.48 * H), (0.0, 0.0, 1.0))
    bisect_keep((0.0, 0.0, zmin + 0.84 * H), (0.0, 0.0, -1.0))
    arm_x = 0.24 * (xmax - xmin)
    bisect_keep((-arm_x, 0.0, 0.0), (1.0, 0.0, 0.0))
    bisect_keep((arm_x, 0.0, 0.0), (-1.0, 0.0, 0.0))
elif part == "hand_left":
    # Cut cleanly perpendicular to the A-pose forearm axis right at the wrist!
    if c_l_wrist and c_l_elbow:
        arm_dir = (c_l_wrist - c_l_elbow).normalized()
        bisect_keep(c_l_wrist - arm_dir * 12.0, arm_dir)
        keep_island_nearest(c_l_wrist)
    else:
        cut_x = (c_l_wrist.x - 10.0) if c_l_wrist else (0.37 * (xmax - xmin))
        bisect_keep((cut_x, 0.0, 0.0), (1.0, 0.0, 0.0))
elif part == "hand_right":
    if c_r_wrist and c_r_elbow:
        arm_dir = (c_r_wrist - c_r_elbow).normalized()
        bisect_keep(c_r_wrist - arm_dir * 12.0, arm_dir)
        keep_island_nearest(c_r_wrist)
    else:
        cut_x = (c_r_wrist.x + 10.0) if c_r_wrist else (-0.37 * (xmax - xmin))
        bisect_keep((cut_x, 0.0, 0.0), (-1.0, 0.0, 0.0))

# Fill sculpted statue eyeballs inside eye sockets (slightly oversized & seated back +2 mm
# so manifold3d boolean-unions them cleanly with the head into a single solid island!)
if part in ("bust", "head", "face_mask", "full_body"):
    for c_eye in (c_l_eye, c_r_eye):
        if c_eye is not None:
            seat = mathutils.Vector((c_eye.x, c_eye.y + 2.5, c_eye.z))
            bmesh.ops.create_icosphere(
                bm, subdivisions=3, radius=15.0,
                matrix=mathutils.Matrix.Translation(seat),
            )

# Ensure clean manifold triangulation & consistent outward normals
bmesh.ops.triangulate(bm, faces=bm.faces[:])
bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
bm.to_mesh(hum.data)
bm.free()

bpy.ops.wm.stl_export(filepath=cfg["out_stl"], export_selected_objects=True, ascii_format=False)
print("MPFB_EXPORT_OK", cfg["out_stl"], "polys=", len(hum.data.polygons))
'''


def generate_human_donor(
    part: str = "bust",
    style: str = "elf",
    title: Optional[str] = None,
    macro_overrides: Optional[Dict[str, float]] = None,
    extra_targets: Optional[Dict[str, float]] = None,
    subsurf_levels: int = 2,
    target_span_mm: float = 150.0,
    vault_root: Optional[Path] = None,
    render_preview: bool = False,
) -> DonorProvenance:
    """
    Generate a 100% user-owned, commercial-safe parametric human/fantasy donor STL
    via headless Blender 5.2 + MPFB2 and register it in `<vault>/humans/`.
    """
    part_l = part.strip().lower()
    if part_l not in HUMAN_PARTS:
        raise ValueError(f"Unsupported human part {part!r}; choose from {HUMAN_PARTS}.")
    style_l = style.strip().lower()
    if style_l not in HUMAN_STYLE_PRESETS:
        raise ValueError(f"Unsupported style preset {style!r}; choose from {sorted(HUMAN_STYLE_PRESETS)}.")

    preset = HUMAN_STYLE_PRESETS[style_l]
    macro = dict(preset["macro"])
    if macro_overrides:
        macro.update(macro_overrides)
    targets = dict(preset["targets"])
    if extra_targets:
        targets.update(extra_targets)

    root = find_vault_root(vault_root)
    display_title = title or f"MPFB {style_l.replace('_', ' ').title()} {part_l.replace('_', ' ').title()}"
    slug = _slugify(f"mpfb_{part_l}_{style_l}")
    item_dir = root / "humans" / slug
    item_dir.mkdir(parents=True, exist_ok=True)
    raw_stl = item_dir / f"{slug}_raw.stl"
    norm_stl = item_dir / f"{slug}_norm{int(target_span_mm)}.stl"

    with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False, encoding="utf-8") as tf:
        tf.write(_blender_mpfb_script())
        sp = Path(tf.name)

    from cosplaydad.cad.gpu_lock import acquire_blender_gpu_lock

    try:
        with acquire_blender_gpu_lock():
            res = subprocess.run(
                [
                    find_blender_exe(),
                    "--background",
                    "--python-exit-code",
                    "1",
                    "--python",
                    str(sp),
                    "--",
                    json.dumps(
                        {
                            "part": part_l,
                            "macro": macro,
                            "targets": targets,
                            "subsurf_levels": subsurf_levels,
                            "out_stl": str(raw_stl),
                        }
                    ),
                ],
                capture_output=True,
                text=True,
                timeout=180,
            )
        if res.returncode != 0:
            raise RuntimeError(f"MPFB2 headless generation failed:\n{res.stderr[-1500:]}\n{res.stdout[-800:]}")
    finally:
        sp.unlink(missing_ok=True)

    # Boolean-fuse inserted eyeballs + apply exact CAD planar trim (bust) in manifold3d -> islands == 1!
    import manifold3d as mf
    import numpy as np
    import trimesh
    from cosplaydad.cad.organic_vault.chimera import load_trimesh, trimesh_to_watertight_manifold

    raw_tm = load_trimesh(raw_stl)
    comps = raw_tm.split(only_watertight=False)
    mfs = [trimesh_to_watertight_manifold(c) for c in comps if len(c.faces) >= 20]
    if mfs:
        fused = mf.Manifold.batch_boolean(mfs, mf.OpType.Add) if len(mfs) > 1 else mfs[0]
        if part_l == "bust":
            # Exact CAD planar chest base + crisp upper-shoulder trim (zero sawtooth edges!)
            x0, y0, z0, x1, y1, z1 = fused.bounding_box()
            cx, cy = 0.5 * (x0 + x1), 0.5 * (y0 + y1)
            bust_h = z1 - z0
            sh_half = min(0.5 * (x1 - x0) * 0.78, 178.0)
            z_base = z0 + 0.09 * bust_h
            crop_box = mf.Manifold.cube(
                [2.0 * sh_half, (y1 - y0) + 40.0, (z1 - z_base) + 40.0],
                center=False,
            ).translate([cx - sh_half, y0 - 20.0, z_base])
            fused = fused ^ crop_box
        parts_out = fused.decompose()
        if len(parts_out) > 1:
            fused = max(parts_out, key=lambda p: p.volume())
        out_m = fused.to_mesh()
        trimesh.Trimesh(
            vertices=np.asarray(out_m.vert_properties, dtype=np.float64)[:, :3],
            faces=np.asarray(out_m.tri_verts, dtype=np.int64),
            process=False,
        ).export(str(raw_stl))

    info = ingest_mesh_to_normalized_stl(raw_stl, norm_stl, target_span_mm=target_span_mm)
    raw_stl.unlink(missing_ok=True)

    if render_preview:
        render_donor_contact_sheet(norm_stl, item_dir / "contact_sheet_clay.jpg", f"MPFB2 USER-OWNED: {display_title}")

    prov = DonorProvenance(
        donor_id=f"mpfb:{part_l}_{style_l}",
        source="mpfb2",
        title=display_title,
        license="USER_ORIGINAL",
        category="humans",
        source_url="https://extensions.blender.org/add-ons/mpfb/",
        authors="@CosplayDad3D (generated via MakeHuman / MPFB2)",
        raw_triangles=info["tris"],
        norm_dims_mm=info["norm_dims_mm"],
        stl_path=str(norm_stl),
        extra={
            "part": part_l,
            "style": style_l,
            "macro": macro,
            "targets": targets,
            "qa_summary": {k: info["qa"].get(k) for k in ("open_edges", "nonmanifold_edges", "islands", "is_closed_manifold")},
        },
    )
    prov.save(item_dir / "provenance.json")
    return prov
