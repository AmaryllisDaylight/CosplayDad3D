"""Unit & watertightness smoke tests for the graduated AutoLab V4–V7 CAD SDKs."""

from __future__ import annotations

from pathlib import Path

import numpy as np

from cosplaydad.cad import parts, render
from cosplaydad.labs.autolab import (
    audit_prop_stl,
    export_manifold_stl,
    render_edge_on_audit4,
    save_zone_ids_for_stl,
)


def test_v4_v7_domain_submodules_and_flagship_exports() -> None:
    submodules = [
        "arcane_botanical",
        "mechanisms",
        "organic_sculpt",
        "print_assembly",
        "selective_finish",
        "shields",
        "subd_sculpt",
        "wearable_armor",
    ]
    for mod_name in submodules:
        assert hasattr(parts, mod_name), f"Missing submodule {mod_name}"

    flagships = [
        "ShieldDomeSurface",
        "lego_shield_dome_shell",
        "FinishZoneSpec",
        "SelectiveFinishConfig",
        "apply_selective_finish",
        "subd_cage_to_manifold",
        "build_subd_viking_bolster",
        "build_subd_viking_cocked_hat_pommel",
        "build_subd_elven_saber_guard",
        "build_subd_elven_beak_pommel",
        "OrganicSDFScene",
        "tps_warp_points",
        "HeadClearanceField",
        "export_binary_stl_from_manifold",
        "acquire_blender_gpu_lock",
        "auto_split_at_collar_seams",
        "lego_hidden_dovetail_hex_key",
        "lego_led_diffuser_bay",
        "build_pip_knuckle_hinge",
        "build_involute_spur_gear",
        "build_conical_bevel_gear",
        "build_brilliant_briolette_teardrop",
        "make_hollow_diffuser_shell",
    ]
    for sym in flagships:
        assert hasattr(parts, sym), f"Missing flagship export {sym}"


def test_shields_dome_shell_watertight() -> None:
    surf = parts.ShieldDomeSurface(rx=120.0, rz=120.0, dome_x=18.0, dome_z=18.0, radial_dome=True)
    outline = parts.outline_round(radius=110.0, segs=48)
    shell = parts.lego_shield_dome_shell(surf, outline, thickness_mm=8.0, nu=20, nv=20)
    assert shell.num_tri() > 500
    assert shell.volume() > 50_000.0


def test_mechanisms_conical_pip_hinge_and_gears() -> None:
    hinge = parts.build_pip_knuckle_hinge(total_height=50.0, n_knuckles=5, conical_pip=True, segs=24)
    assert "fixed" in hinge and "moving" in hinge
    assert hinge["fixed"].volume() > 100.0
    assert hinge["moving"].volume() > 100.0
    spur = parts.build_involute_spur_gear(module=1.5, n_teeth=16, thickness=5.0, bore_r=3.0)
    assert spur.num_tri() > 200 and spur.volume() > 500.0
    bevel = parts.build_conical_bevel_gear(module=0.8, n_teeth=12, face_width=3.5)
    assert bevel.num_tri() > 200 and bevel.volume() > 50.0


def test_print_assembly_hex_key_diffuser_and_gpu_lock(tmp_path: Path) -> None:
    key_pack = parts.lego_hidden_dovetail_hex_key(across_flats_mm=14.0, half_length_mm=14.0)
    assert key_pack["key_world"].volume() > 500.0
    assert key_pack["key_local_printable"].volume() > 500.0
    assert key_pack["mortise_cutter"].volume() > key_pack["key_world"].volume()

    diff = parts.lego_led_diffuser_bay(outer_radius_mm=36.0, height_mm=80.0, wall_mm=1.64)
    assert diff["diffuser"].volume() > 1000.0

    lock_file = tmp_path / "test_gpu.lock"
    with parts.acquire_blender_gpu_lock(timeout_s=5.0, lock_path=lock_file) as acquired:
        assert acquired == lock_file
        assert lock_file.exists()
    assert not lock_file.exists()


def test_arcane_botanical_crystal_and_diffuser_shell() -> None:
    crystal = parts.build_brilliant_briolette_teardrop(radius=18.0, height=64.0, n_sides=10)
    assert crystal.num_tri() > 100 and crystal.volume() > 5_000.0
    diffuser = parts.make_hollow_diffuser_shell(crystal, wall_mm=1.64, led_entry_bore_r=6.0)
    assert diffuser.num_tri() > 100 and 0.0 < diffuser.volume() < crystal.volume()


def test_organic_sculpt_tps_warp_and_fang() -> None:
    pts = np.array([[0.0, 0.0, 0.0], [10.0, 0.0, 0.0], [0.0, 10.0, 0.0], [0.0, 0.0, 10.0]])
    dst = pts + np.array([1.0, -0.5, 2.0])
    warped = parts.tps_warp_points(pts, pts, dst)
    assert np.allclose(warped, dst, atol=1e-2)
    fang = parts.build_analytical_fang([0.0, 0.0, 0.0], [0.0, 0.0, 1.0], length_mm=12.0)
    assert fang.num_tri() > 50 and fang.volume() > 10.0


def test_wearable_armor_float32_nudger_exports_closed_manifold(tmp_path: Path) -> None:
    fang = parts.build_analytical_fang([0.0, 0.0, 0.0], [0.0, 0.0, 1.0], length_mm=16.0, base_r=3.0)
    out_stl = tmp_path / "nudged_test.stl"
    parts.export_binary_stl_from_manifold(fang, out_stl)
    assert out_stl.exists() and out_stl.stat().st_size > 84
    qa = audit_prop_stl(out_stl)
    assert qa["open_edges"] == 0
    assert qa["nonmanifold_edges"] == 0
    assert qa["islands"] == 1


def test_selective_finish_config_defaults() -> None:
    cfg = parts.SelectiveFinishConfig()
    assert cfg.remesh_mode == "isotropic_feature_locked"
    assert cfg.max_tris <= 350_000
    z = parts.FinishZoneSpec(name="blade_flat", zone_type="forged_steel", z_range=(100.0, 300.0))
    assert z.zone_type == "forged_steel"


def test_subd_sculpt_bolster_watertight(tmp_path: Path) -> None:
    bolster = parts.build_subd_viking_bolster(z_bot=0.0, z_top=28.0, half_w=34.0, half_y=14.0, levels=2)
    assert bolster.num_tri() > 200
    assert bolster.volume() > 15_000.0
    out_stl = tmp_path / "subd_bolster.stl"
    export_manifold_stl(bolster, out_stl)
    qa = audit_prop_stl(out_stl)
    assert qa["open_edges"] == 0
    assert qa["nonmanifold_edges"] == 0
    assert qa["degenerate_tris"] == 0
    assert qa["islands"] == 1


def test_selective_finish_watertight_and_edge_lock_smoke(tmp_path: Path) -> None:
    from cosplaydad.cad.libs import dagger_geometry as dg

    # Build a compact tapered diamond blade + tang (sharp bevel edges on +-X, forged flat belly)
    rings = [
        np.array([[-16.0, 0.0, 0.0], [0.0, 6.5, 0.0], [16.0, 0.0, 0.0], [0.0, -6.5, 0.0]], dtype=np.float64),
        np.array([[-18.0, 0.0, 45.0], [0.0, 6.0, 45.0], [18.0, 0.0, 45.0], [0.0, -6.0, 45.0]], dtype=np.float64),
        np.array([[-14.0, 0.0, 95.0], [0.0, 4.2, 95.0], [14.0, 0.0, 95.0], [0.0, -4.2, 95.0]], dtype=np.float64),
        np.array([[-1.2, 0.0, 120.0], [0.0, 0.6, 120.0], [1.2, 0.0, 120.0], [0.0, -0.6, 120.0]], dtype=np.float64),
    ]
    blade = dg.loft_rings_manifold(rings, cap_ends=True, name="smoke_blade")
    raw_stl = tmp_path / "smoke_blade_raw.stl"
    fin_stl = tmp_path / "smoke_blade_fin.stl"
    tel_json = tmp_path / "smoke_blade_tel.json"
    export_manifold_stl(blade, raw_stl)

    zones = [
        parts.FinishZoneSpec(name="bolster_zone", zone_type="cast_metal", z_range=(0.0, 28.0), priority=10),
        parts.FinishZoneSpec(name="blade_forged", zone_type="forged_metal", z_range=(28.0, 120.0), priority=10),
        parts.FinishZoneSpec(
            name="razor_edge_pos",
            zone_type="protect_edge",
            z_range=(28.0, 120.0),
            x_range=(11.0, 25.0),
            priority=30,
        ),
        parts.FinishZoneSpec(
            name="razor_edge_neg",
            zone_type="protect_edge",
            z_range=(28.0, 120.0),
            x_range=(-25.0, -11.0),
            priority=30,
        ),
    ]
    cfg = parts.SelectiveFinishConfig(
        max_tris=25_000,
        remesh_mode="isotropic_feature_locked",
        remesh_target_edge_mm=3.2,
        remesh_iterations=2,
        forged_style="blacksmith_concave_peens",
        forged_peen_depth_mm=0.28,
        cast_grain_mm=0.14,
        zones=zones,
    )
    tel = parts.apply_selective_finish(raw_stl, fin_stl, config=cfg, telemetry_out=tel_json)
    assert fin_stl.is_file() and tel_json.is_file()
    assert tel["voxel_remesh_used"] is False
    assert tel["max_disp_edge_core_mm"] == 0.0
    qa = tel["qa"]
    assert qa["qa_pass"] is True
    assert qa["open_edges"] == 0
    assert qa["nonmanifold_edges"] == 0
    assert qa["degenerate_tris"] == 0
    assert qa["islands"] == 1


def test_edge_audit_render_zones_and_4panel_sheet(tmp_path: Path) -> None:
    from PIL import Image

    assert "edge_audit4" in render.PRESETS
    bolster = parts.build_subd_viking_bolster(z_bot=0.0, z_top=60.0, half_w=24.0, half_y=10.0, levels=1)
    stl_p = tmp_path / "audit_prop.stl"
    export_manifold_stl(bolster, stl_p)

    zones = [
        parts.FinishZoneSpec(name="lower_cast", zone_type="cast_metal", z_range=(0.0, 30.0), priority=10),
        parts.FinishZoneSpec(name="upper_forged", zone_type="forged_metal", z_range=(30.0, 60.0), priority=10),
    ]
    z_npy = save_zone_ids_for_stl(stl_p, zones)
    assert z_npy.is_file()
    z_arr = np.load(z_npy)
    assert len(z_arr) > 0 and set(np.unique(z_arr).tolist()).issubset({0, 1})

    out_png = tmp_path / "edge_audit4_test.png"
    res = render_edge_on_audit4(
        stl_p,
        out_png,
        zones_npy=z_npy,
        width=760,
        height=300,
        samples=16,
    )
    assert res == out_png.resolve() and out_png.is_file()
    with Image.open(out_png) as im:
        assert im.width >= 700
        assert im.height == 336  # 300px panels + 36px header bar
