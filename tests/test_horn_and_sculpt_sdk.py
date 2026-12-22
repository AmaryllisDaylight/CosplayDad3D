"""Fast offline unit tests for V9 Horn Forge, Local 3D Sculpt Surgery, and Ortho Sculpt SDKs."""

from __future__ import annotations

import manifold3d as mf
import numpy as np

from cosplaydad.cad.parts import (
    FANG_PRESETS,
    FangSpec,
    HORN_PRESETS,
    HornSpec,
    SculptVolume,
    ToothStation,
    apply_concave_junction_fillet,
    build_alveolar_socket,
    build_curved_dragon_fang,
    build_dental_arcade,
    build_horn_socket_boss,
    build_sculpted_horn,
    build_sculpted_tooth,
    mirror_x_manifold,
    replace_neural_teeth_with_fang_forge,
    replace_region_with_horn_forge,
    sculpt_cranial_osteology_and_sutures,
    sharpen_bone_crests_mesh,
    symmetrize_manifold_x,
)


def test_horn_forge_presets_and_watertight_geometry() -> None:
    pts = [(0.0, 0.0, 0.0), (14.0, 12.0, 18.0), (26.0, 28.0, 38.0), (20.0, 38.0, 56.0)]
    rads = [12.0, 9.5, 6.0, 1.0]
    for preset_name in ("dragon_crown_lyre", "dragon_cheek_sabre", "dragon_temporal_spur"):
        spec = HornSpec(**HORN_PRESETS[preset_name].to_dict())
        spec.n_samples = 48
        spec.n_circ = 36
        horn = build_sculpted_horn(pts, rads, spec=spec, mirror_twist=1.0)
        assert horn.status() == mf.Error.NoError
        assert not horn.is_empty()
        assert horn.volume() > 500.0
        mir = mirror_x_manifold(horn)
        assert mir.status() == mf.Error.NoError
        assert abs(mir.volume() - horn.volume()) / horn.volume() < 1e-4


def test_horn_socket_boss_and_curved_fang_watertight() -> None:
    boss = build_horn_socket_boss([(0.0, 0.0, 0.0), (10.0, 8.0, 12.0)], base_radius=12.0, n_samples=16, n_circ=28)
    assert boss.status() == mf.Error.NoError
    assert boss.volume() > 200.0

    fang = build_curved_dragon_fang(
        (10.0, -40.0, 30.0), (0.0, 0.15, -1.0), length_mm=18.0, base_r=3.5, curve_dir=(0.0, 1.0, 0.0), curve_amt=2.8
    )
    assert fang.status() == mf.Error.NoError
    assert fang.volume() > 100.0


def test_local_3d_sculpt_surgery_and_symmetry_pipeline() -> None:
    # Build an asymmetric synthetic cranium blob and verify symmetry weld, bone sharpening,
    # suture carving, and Horn Forge hybrid replacement all preserve 100% closed manifold!
    cranium = mf.Manifold.sphere(28.0, 40) + mf.Manifold.sphere(10.0, 24).translate([22.0, 5.0, 14.0])
    sym = symmetrize_manifold_x(cranium, keep_side="pos_x", fillet_seam=True)
    assert sym.status() == mf.Error.NoError
    x0, _, _, x1, _, _ = sym.bounding_box()
    assert abs(x0 + x1) < 0.5  # Exact bilateral X symmetry!

    sharp = sharpen_bone_crests_mesh(sym, strength=0.45, iters=1, bilateral_iters=1)
    assert sharp.status() == mf.Error.NoError

    sutured = sculpt_cranial_osteology_and_sutures(
        sharp,
        suture_specs=[
            {
                "pts": [(0.0, 20.0, 20.0), (12.0, 22.0, 8.0), (18.0, 18.0, -6.0)],
                "depth_mm": 1.2,
                "width_mm": 2.6,
                "mirror_x": True,
                "meander_mm": 1.5,
                "seed": 7,
            }
        ],
        occipital_grain_fn=lambda v: np.clip(v[:, 1] / 10.0, 0.0, 1.0),
        grain_amp_mm=0.5,
    )
    assert sutured.status() == mf.Error.NoError

    # Trim right/left old nubs and replace with Horn Forge horns + concave fillet!
    trim_r = mf.Manifold.cube([25.0, 30.0, 30.0], center=True).translate([30.0, 5.0, 18.0])
    spec = HornSpec(**HORN_PRESETS["dragon_temporal_spur"].to_dict())
    spec.n_samples = 32
    spec.n_circ = 28
    horn_r = build_sculpted_horn([(16.0, 4.0, 12.0), (28.0, 12.0, 20.0), (36.0, 22.0, 30.0)], [7.0, 4.5, 1.0], spec=spec)
    sub_sock = mf.Manifold.cylinder(14.0, 6.0, 5.5, 24).translate([0.0, 0.0, -30.0])

    hybrid = replace_region_with_horn_forge(
        sutured,
        trim_cutters=[trim_r, mirror_x_manifold(trim_r)],
        forge_additions=[horn_r, mirror_x_manifold(horn_r)],
        subtractions=[sub_sock],
        fillet_iters=2,
    )
    assert hybrid.status() == mf.Error.NoError
    assert len(hybrid.decompose()) == 1
    assert hybrid.volume() > 50_000.0


def test_sculpt_volume_and_concave_fillet() -> None:
    xs = np.linspace(-20.0, 20.0, 21, dtype=np.float32)
    ys = np.linspace(-20.0, 20.0, 21, dtype=np.float32)
    zs = np.linspace(-20.0, 20.0, 21, dtype=np.float32)
    sdf = np.full((len(xs), len(ys), len(zs)), 25.0, dtype=np.float32)
    vol = SculptVolume(xs=xs, ys=ys, zs=zs, sdf=sdf)
    vol.add_ellipsoid((0.0, 0.0, 0.0), (14.0, 14.0, 14.0), blend_k=2.0)
    vol.carve_ellipsoid((0.0, -11.0, 0.0), (5.0, 6.0, 5.0), blend_k=1.5)
    m = vol.extract_manifold(edge_length_mm=2.4, bilateral_normal_iters=1, bilateral_vertex_iters=2)
    assert m.status() == mf.Error.NoError
    m2 = apply_concave_junction_fillet(m, concave_deg=30.0, taubin_iters=1)
    assert m2.status() == mf.Error.NoError


def test_fang_forge_all_presets_arcade_and_surgery() -> None:
    # Verify all 6 anatomical dental presets build clean watertight manifolds!
    for preset_name in (
        "dragon_saber_canine",
        "dragon_incisor",
        "dragon_carnassial_molar",
        "boar_tusk",
        "shark_serrated",
        "venom_fang",
    ):
        sp = FangSpec(**FANG_PRESETS[preset_name].to_dict())
        sp.n_samples = 24
        sp.n_circ = 24
        tooth = build_sculpted_tooth(
            base_pt=(12.0, -40.0, 40.0),
            tip_dir=(0.0, 0.15, -1.0),
            length_mm=15.0,
            base_r=3.2,
            curve_dir=(0.0, 1.0, 0.0),
            curve_amt=2.2,
            jaw_tangent=(0.35, 0.94, 0.0),
            spec=sp,
            add_socket=(preset_name == "dragon_saber_canine"),
        )
        assert tooth.status() == mf.Error.NoError
        assert not tooth.is_empty()
        assert tooth.volume() > 80.0

    sock = build_alveolar_socket((10.0, -30.0, 35.0), (0.0, 0.0, -1.0), (0.3, -0.95, 0.0), base_r=3.4)
    assert sock.status() == mf.Error.NoError
    assert sock.volume() > 50.0

    # Build a full curved interlocking dental arcade + test neural-tooth trim-and-replace surgery!
    jaw = mf.Manifold.cylinder(14.0, 24.0, 22.0, 36).translate([0.0, -35.0, 38.0])
    arch = [(0.0, -56.0, 39.0), (12.0, -50.0, 39.5), (20.0, -38.0, 41.0), (22.0, -24.0, 42.0)]
    stations = [
        ToothStation(u=0.08, preset="dragon_incisor", length_mm=8.5, base_r=2.0, add_socket=False),
        ToothStation(u=0.28, preset="dragon_saber_canine", length_mm=18.0, base_r=3.6, add_socket=True),
        ToothStation(u=0.58, preset="dragon_carnassial_molar", length_mm=11.0, base_r=2.3, add_socket=True),
        ToothStation(u=0.88, preset="dragon_carnassial_molar", length_mm=9.0, base_r=2.0, add_socket=False),
    ]
    arcade = build_dental_arcade(arch, stations, bite_sign=-1.0, mirror_x=True)
    assert arcade.status() == mf.Error.NoError
    trim = mf.Manifold.cube([30.0, 12.0, 8.0], center=True).translate([0.0, -56.0, 34.0])
    out = replace_neural_teeth_with_fang_forge(jaw, [trim], [arcade], fillet_iters=1)
    assert out.status() == mf.Error.NoError
    assert len(out.decompose()) == 1

