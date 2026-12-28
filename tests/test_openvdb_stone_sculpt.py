"""Fast offline unit tests for the graduated Path A OpenVDB Stone & Gothic Craft SDK."""

from __future__ import annotations

import manifold3d as mf

from cosplaydad.cad import parts, sculpt
from cosplaydad.cad.parts.gothic_stone_craft import (
    build_blind_gothic_arcade_frieze_y,
    build_chamfered_corbel_cornice_y,
    build_cross_course_fracture_y,
    build_organic_quarry_plinth_y,
    build_radial_voussoir_arch_y,
    build_zoned_ashlar_with_brick_spalls_y,
    gothic_arch_polygon_xz,
)
from cosplaydad.cad.parts.openvdb_stone_sculpt import OpenVDBStoneConfig, sculpt_manifold_openvdb


def test_lazy_facade_exports():
    assert sculpt.openvdb_stone_sculpt.sculpt_manifold_openvdb is sculpt_manifold_openvdb
    assert parts.sculpt_manifold_openvdb is sculpt_manifold_openvdb
    assert parts.OpenVDBStoneConfig is OpenVDBStoneConfig
    assert parts.build_organic_quarry_plinth_y is build_organic_quarry_plinth_y


def test_openvdb_config_defaults_and_polarity():
    cfg_neg = OpenVDBStoneConfig(preset="plinth_cobble", exterior_y_sign=-1.0, y_mortar=-4.2)
    cfg_pos = OpenVDBStoneConfig(
        preset="masonry_and_crumble",
        exterior_y_sign=+1.0,
        y_interior_clamp=-4.48,
        protect_boxes=[(-55.0, -48.0, -30.0, 6.0, 0.0, 100.0)],
    )
    cfg_scat = OpenVDBStoneConfig(
        preset="scatter_stone_360",
        voxel_size=0.18,
        target_tris=100_000,
        intensity=1.0,
        trim_boxes=[(-12.0, 12.0, -12.0, 12.0, 35.0, 58.0)],
    )
    assert cfg_neg.exterior_y_sign == -1.0
    assert cfg_pos.y_interior_clamp == -4.48
    assert len(cfg_pos.protect_boxes) == 1
    assert cfg_scat.preset == "scatter_stone_360"
    assert cfg_scat.intensity == 1.0


def test_gothic_stone_craft_watertight_primitives():
    poly = gothic_arch_polygon_xz(0.0, 10.0, 30.0, 48.0, 14.0, n_arc=16)
    assert len(poly) >= 20

    plinth = build_organic_quarry_plinth_y(-18.0, +18.0, 0.0, 14.0, y_wall=+3.6, outward_sign=+1.0, seed=42)
    assert not plinth.is_empty() and plinth.status() == mf.Error.NoError

    ash, sp_cut, brk = build_zoned_ashlar_with_brick_spalls_y(
        -22.0, +22.0, 14.0, 52.0,
        y_wall=+3.6, outward_sign=+1.0,
        spall_ellipses=[(0.0, 34.0, 7.0, 4.5)],
        organic_variety=True, seed=43,
    )
    assert not ash.is_empty() and ash.status() == mf.Error.NoError
    assert not sp_cut.is_empty() and not brk.is_empty()

    arch = build_radial_voussoir_arch_y(0.0, 30.0, 9.5, 48.0, y_wall=+3.6, outward_sign=+1.0, seed=44)
    assert not arch.is_empty() and arch.status() == mf.Error.NoError

    arcade = build_blind_gothic_arcade_frieze_y(-24.0, +24.0, 70.0, 79.4, y_wall=+3.6, outward_sign=+1.0)
    assert not arcade.is_empty() and arcade.status() == mf.Error.NoError

    cornice = build_chamfered_corbel_cornice_y(-24.0, +24.0, 104.0, 109.5, 112.0, y_wall=+3.6, outward_sign=+1.0)
    assert not cornice.is_empty() and cornice.status() == mf.Error.NoError

    crack = build_cross_course_fracture_y([(-5.0, 20.0), (0.0, 26.0), (4.0, 32.0)], y_surface=+4.4, outward_sign=+1.0)
    assert not crack.is_empty() and crack.status() == mf.Error.NoError
