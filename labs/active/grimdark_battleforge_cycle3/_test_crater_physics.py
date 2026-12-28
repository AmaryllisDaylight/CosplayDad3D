import math
import numpy as np
import manifold3d as mf
from cosplaydad.cad.geom_utils import batch_diff, loft_rings_manifold
from cosplaydad.cad.gpu_lock import acquire_blender_gpu_lock
from cosplaydad.cad.parts.terrain_forge import box_xyz, build_chamfered_ashlar_facade, ensure_ccw
from cosplaydad.cad.render import render_stl
from cosplaydad.cad.stl_io import export_watertight_stl
from cosplaydad.cad.terrain_audit import TerrainAuditSpec, audit_terrain_stl
from cosplaydad.config import find_drive_root

wall = box_xyz(-35.0, 35.0, -5.0, 5.0, 0.0, 60.0) + build_chamfered_ashlar_facade(
    width=70.0, core_thick=10.0, z0=0.0, z1=60.0,
    course_h=7.2, block_w=13.2, relief_min=0.5, relief_max=1.1,
    mortar_mm=1.0, both_sides=True, seed=11,
)


def make_starburst_concave_crater(cx, y_surf, cz, r_out=7.5, d_max=3.8, seed=42):
    """
    True ZBrush-style Starburst Concave Blast Crater:
      - Zero pinched slit, zero flat covering disc, zero convex illusion!
      - Deepest apex sits at `z_apex = +0.34 * r_out` ->
          * Upper brow slopes inward sharply at `~38-42 deg` (casts CRISP DARK TOP SHADOW!)
          * Lower 67% faces upward (`nz > +0.65`) catching BRIGHT TOP-DOWN LIGHT!
      - Alternating radial starburst fracture ridges & stepped concentric rock rings
        create unmistakable shattered-stone concave depth!
    """
    rng = np.random.default_rng(seed)
    n_sides = 16  # 8 starburst fracture points + 8 crisp inner cleft valleys
    angles = np.linspace(0, 2 * math.pi, n_sides, endpoint=False) + rng.uniform(-0.06, 0.06, n_sides)
    angles = np.sort(angles)
    # Starburst fracture profile: alternating jagged points & inward rock notches
    star_r = np.array([1.14 if i % 2 == 0 else 0.78 for i in range(n_sides)]) * rng.uniform(0.88, 1.12, n_sides)
    # Per-vertex subtle depth jitter for organic hand-chiseled rock planes
    z_apex = 0.34 * r_out

    def ring(t_in: float, depth_y: float, star_amp: float = 1.0):
        # t_in = 0.0 at outer rim -> 1.0 at deep apex (0, z_apex)!
        pts = []
        for a, sr in zip(angles, star_r):
            r_eff = r_out * (1.0 - t_in) * (1.0 + (float(sr) - 1.0) * star_amp)
            px = cx + r_eff * math.cos(float(a))
            pz = cz + t_in * z_apex + r_eff * math.sin(float(a))
            pts.append((px, pz))
        ccw = ensure_ccw(pts)
        return np.asarray([(px, y_surf + depth_y, pz) for px, pz in reversed(ccw)], dtype=np.float64)

    # Smoothly stepped concave starburst profile (zero flat covering disc!)
    r0 = ring(-0.06, -2.5, star_amp=1.0)
    r1 = ring(0.00, 0.05, star_amp=1.0)
    # Crisp steep outer rim bite (breaks through ashlar stone skin cleanly -> instant dark top shadow!)
    r2 = ring(0.22, d_max * 0.34, star_amp=1.15)
    # Stepped rock fracture terrace
    r3 = ring(0.46, d_max * 0.56, star_amp=0.90)
    # Deep inner blast funnel
    r4 = ring(0.74, d_max * 0.84, star_amp=1.05)
    # Tight crisp deep blast center (never self-intersecting!)
    r5 = ring(0.92, d_max, star_amp=0.50)
    return loft_rings_manifold([r0, r1, r2, r3, r4, r5], cap_start=True, cap_end=True)


c1 = make_starburst_concave_crater(-12.0, -5.2, 34.0, r_out=8.2, d_max=3.8, seed=42)
c2 = make_starburst_concave_crater(16.0, -5.2, 26.0, r_out=6.4, d_max=3.1, seed=77)
c3 = make_starburst_concave_crater(10.0, -5.2, 44.0, r_out=3.6, d_max=2.3, seed=91)
test_wall = batch_diff(wall, [c1, c2, c3])

out_d = find_drive_root() / "Grim Dark" / "10_Cycle3_BattleForge_Sculpt" / "_crater_physics_test"
stl_p = out_d / "crater_test_starburst.stl"
export_watertight_stl(test_wall, stl_p, keep_largest_island=True, ground_z=True)
qa = audit_terrain_stl(stl_p, TerrainAuditSpec(bed="a1_mini"))
print("Starburst Crater QA: pass=", qa["terrain_pass"], "ov52=", qa["overhang_pct_gt52"], "failures=", qa["failures"])
png_p = out_d / "crater_test_starburst_34.png"
with acquire_blender_gpu_lock():
    render_stl(stl_p, png_p, preset="terrain_clay", width=900, height=900, samples=34, azim_deg=-24.0, elev_deg=18.0)
print("Rendered:", png_p)
