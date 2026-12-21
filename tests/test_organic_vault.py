"""Unit & guardrail tests for `cosplaydad.cad.organic_vault` (License Gate + Anti-Clone Novelty Gate)."""

from __future__ import annotations

import math
from pathlib import Path

import manifold3d as mf
import numpy as np
import pytest
import trimesh

from cosplaydad.cad.organic_vault import (
    LicenseViolationError,
    NoveltyGateError,
    assert_commercial_safe_license,
    carve_asymmetric_battle_scars,
    expand_query_token_groups,
    export_forged_derivative,
    fuse_with_hardware,
    list_vault_donors,
    load_trimesh,
    matches_expanded_query,
    register_local_scan,
    register_nih3d_scan,
    search_local_vault,
    solidify_botanical_donor,
    splice_chimera_donors,
    stamp_organic_relief_onto_surface,
    stylize_anatomical_warp,
    trimesh_to_watertight_manifold,
    twist_and_bend_along_spine,
    verify_transformative_divergence,
)
from cosplaydad.cad.parts.wearable_armor import export_binary_stl_from_manifold
from cosplaydad.cli import main as cd3d_main
from cosplaydad.labs.autolab import audit_prop_stl


def _make_synthetic_organic_donor() -> trimesh.Trimesh:
    """Create a rich, asymmetric closed watertight synthetic donor mesh (high-res bumpy ellipsoid)."""
    ico = trimesh.creation.icosphere(subdivisions=3, radius=40.0)
    v = np.asarray(ico.vertices, dtype=np.float64)
    # Give distinct X/Y/Z aspect + organic brow/snout lumps so PCA axes are non-degenerate
    v[:, 0] *= 0.85
    v[:, 1] *= 1.35
    v[:, 2] *= 1.05
    bump = 1.0 + 0.12 * np.sin(v[:, 1] * 0.11) * np.cos(v[:, 0] * 0.14) + 0.08 * np.sin(v[:, 2] * 0.15)
    ico.vertices = v * bump[:, None]
    return ico


def test_license_gate_allows_cc0_and_blocks_nc_and_maker_sites() -> None:
    assert assert_commercial_safe_license("CC0-1.0", "https://huggingface.co/datasets/codepawl/smithsonian-3d-glb") == "CC0-1.0"
    assert assert_commercial_safe_license("cc0", "https://polyhaven.com/a/dead_tree_trunk") == "CC0-1.0"
    assert assert_commercial_safe_license("Public Domain") == "PUBLIC_DOMAIN"
    assert assert_commercial_safe_license("user_original") == "USER_ORIGINAL"

    # Must reject Non-Commercial / No-Deriv / MakerWorld standard licenses
    for bad_lic in ("CC BY-NC", "CC BY-NC-SA 4.0", "CC BY-ND", "Standard Digital File License", ""):
        with pytest.raises(LicenseViolationError):
            assert_commercial_safe_license(bad_lic)

    # Must hard-block NC academic portals & maker upload sites regardless of claimed license
    for bad_url in (
        "https://www.morphosource.org/concern/media/000123",
        "https://openheritage3d.org/project.php?id=abc",
        "https://www.thingiverse.com/thing:12345",
        "https://makerworld.com/en/models/12345",
        "https://www.printables.com/model/12345",
        "https://www.myminifactory.com/object/3d-print-12345",
    ):
        with pytest.raises(LicenseViolationError):
            assert_commercial_safe_license("CC0-1.0", source_url=bad_url)


def test_novelty_gate_rejects_raw_clone_and_trivial_scale_rotate() -> None:
    donor = _make_synthetic_organic_donor()

    # 1. Exact clone must FAIL even if someone falsely claims transforms
    raw_res = verify_transformative_divergence(
        donor, [donor], transforms_applied=["tps_anatomical_warp", "hardware_fusion"]
    )
    assert not raw_res.passed
    assert raw_res.min_chamfer_divergence_pct < 3.0

    # 2. Scale (2.3x) + translate + arbitrary 3D rotation MUST STILL FAIL!
    lazy = donor.copy()
    lazy.apply_scale(2.3)
    rot = trimesh.transformations.euler_matrix(math.radians(37), math.radians(-52), math.radians(118))
    lazy.apply_transform(rot)
    lazy.apply_translation([85.0, -42.0, 210.0])

    lazy_res = verify_transformative_divergence(
        lazy, [donor], transforms_applied=["tps_anatomical_warp", "hardware_fusion"]
    )
    assert not lazy_res.passed, f"Lazy scale/rotate fooled gate: {lazy_res}"
    assert lazy_res.min_chamfer_divergence_pct < 5.0


def test_novelty_gate_passes_forged_chimera_and_exports_watertight_stl(tmp_path: Path) -> None:
    donor_a = _make_synthetic_organic_donor()
    donor_b = trimesh.creation.cylinder(radius=14.0, height=130.0, sections=32)

    raw_a_path = tmp_path / "raw_donor_a.stl"
    raw_b_path = tmp_path / "raw_donor_b.stl"
    donor_a.export(str(raw_a_path))
    donor_b.export(str(raw_b_path))

    # Apply real transformative pipeline: TPS anatomical warp + spine twist/bend + scars + chimera + EmberCore collar
    warped_a = stylize_anatomical_warp(
        donor_a, flare_x=0.45, elongate_y=0.38, brow_scowl_z=-0.22, crown_sweep_z=0.32, asymmetry_skew=0.14
    )
    warped_a = carve_asymmetric_battle_scars(warped_a, n_scars=3, depth_mm=4.0, width_mm=5.0, seed=7)

    twisted_b = twist_and_bend_along_spine(
        donor_b, twist_deg=140.0, bend_x_mm=32.0, bend_y_mm=18.0, taper_top=0.45, flare_base=1.35
    )

    mat_b = trimesh.transformations.translation_matrix([0.0, 10.0, 55.0])
    chimera_solid = splice_chimera_donors([(warped_a, None), (twisted_b, mat_b)])

    # Fuse crisp hard-surface CosplayDad3D hardware collar + EmberCore bore cutter
    collar = mf.Manifold.cylinder(height=28.0, radius_low=24.0, radius_high=22.0, circular_segments=24).translate([0, 0, -52.0])
    bore = mf.Manifold.cylinder(height=42.0, radius_low=16.15, radius_high=16.15, circular_segments=24).translate([0, 0, -56.0])
    final_solid = fuse_with_hardware(chimera_solid, add_hardware=[collar], subtract_cutters=[bore])

    # Confirm export_forged_derivative REFUSES the unmodified donor
    raw_m = trimesh_to_watertight_manifold(donor_a)
    with pytest.raises(NoveltyGateError):
        export_forged_derivative(
            raw_m,
            tmp_path / "blocked_clone.stl",
            donors=[raw_a_path],
            transforms_applied=["scale_only"],
        )
    assert not (tmp_path / "blocked_clone.stl").exists()

    # Confirm export_forged_derivative ACCEPTS the mutated chimera & produces 0/0/0/1 STL + provenance.json
    out_stl = tmp_path / "forged_chimera_relic.stl"
    stl_p, audit, qa = export_forged_derivative(
        final_solid,
        out_stl,
        donors=[raw_a_path, raw_b_path],
        transforms_applied=[
            "tps_anatomical_warp",
            "spine_twist_bend",
            "battle_scar_carve",
            "chimera_splice",
            "hardware_fusion",
            "embercore_hollow",
        ],
        hardware_fused=["embercore_32mm_collar"],
        notes="Unit test chimera verification",
    )
    assert stl_p.is_file()
    assert audit.passed
    assert audit.novelty_score_0_100 >= 25.0
    assert qa["open_edges"] == 0
    assert qa["nonmanifold_edges"] == 0
    assert qa["islands"] == 1
    assert out_stl.with_suffix(".provenance.json").is_file()


def test_local_vault_registration_and_cli_help(tmp_path: Path) -> None:
    donor = _make_synthetic_organic_donor()
    src_stl = tmp_path / "my_backyard_root.stl"
    donor.export(str(src_stl))

    prov = register_local_scan(
        src_stl,
        title="Backyard Gnarled Root",
        category="wood",
        license_str="user_original",
        vault_root=tmp_path / "vault",
    )
    assert prov.license == "USER_ORIGINAL"
    assert Path(prov.stl_path).is_file()

    donors = list_vault_donors(tmp_path / "vault", category="wood")
    assert len(donors) == 1
    assert donors[0].donor_id == "local:backyard_gnarled_root"

    hits = search_local_vault("gnarled", tmp_path / "vault")
    assert len(hits) == 1 and hits[0].title == "Backyard Gnarled Root"

    # CLI entrypoint smoke check
    assert cd3d_main(["vault", "--help"]) == 0


def test_latin_biology_taxonomy_expansion_and_nih3d_bridge(tmp_path: Path) -> None:
    # Plain-English queries must match scientific Latin museum names
    for query, latin_sample in (
        ("whale", "balaenoptera physalus skeleton"),
        ("shark", "carcharhinus altimus jaw"),
        ("dog", "canis dirus leidy skull"),
        ("wolves", "canis lupus cranium"),
        ("coral", "acropora palmata reef"),
        ("cat", "panthera leo skull"),
        ("dinosaur", "allosaurus fragilis claw"),
    ):
        grps = expand_query_token_groups(query)
        ok, sc = matches_expanded_query(latin_sample, grps)
        assert ok and sc > 0, f"Query {query!r} failed to match {latin_sample!r}"

    # NIH 3D bridge must accept CC0 and block CC-BY-NC
    donor = _make_synthetic_organic_donor()
    src = tmp_path / "nih_skull.stl"
    donor.export(str(src))
    prov = register_nih3d_scan(src, "3DPX-000315", "Human Cranium", license_str="CC0-1.0", vault_root=tmp_path / "v")
    assert prov.donor_id == "nih3d:3DPX-000315"
    assert prov.license == "CC0-1.0"
    assert prov.source_url == "https://3d.nih.gov/entries/3DPX-000315"

    with pytest.raises(LicenseViolationError):
        register_nih3d_scan(src, "3DPX-000999", "NC Scan", license_str="CC BY-NC", vault_root=tmp_path / "v")


def test_botanical_solidifier_turns_paper_thin_leaf_into_watertight_solid(tmp_path: Path) -> None:
    # Build a 0mm paper-thin curved open leaf sheet (NOT watertight!)
    nx, ny = 12, 16
    xs = np.linspace(-20.0, 20.0, nx)
    ys = np.linspace(0.0, 60.0, ny)
    xx, yy = np.meshgrid(xs, ys)
    t = yy / 60.0
    width_env = np.sin(np.pi * t) ** 0.7
    xx = xx * np.maximum(width_env, 0.15)
    zz = 8.0 * np.sin(np.pi * t) + 2.5 * np.abs(xx) / 20.0
    verts = np.column_stack([xx.ravel(), yy.ravel(), zz.ravel()])
    faces = []
    for iy in range(ny - 1):
        for ix in range(nx - 1):
            a = iy * nx + ix
            b, c, d = a + 1, a + nx, a + nx + 1
            faces.append((a, b, d))
            faces.append((a, d, c))
    thin_leaf = trimesh.Trimesh(vertices=verts, faces=np.array(faces, dtype=np.int64), process=False)
    assert not thin_leaf.is_watertight

    solid = solidify_botanical_donor(thin_leaf, wall_mm=2.2)
    assert solid.num_tri() > 200 and solid.volume() > 1_000.0
    out_stl = tmp_path / "solid_leaf.stl"
    export_binary_stl_from_manifold(solid, out_stl)
    qa = audit_prop_stl(out_stl)
    assert qa["open_edges"] == 0
    assert qa["nonmanifold_edges"] == 0
    assert qa["islands"] == 1


def test_stamp_organic_relief_cylinder_plate_and_dome_all_watertight(tmp_path: Path) -> None:
    donor = _make_synthetic_organic_donor()
    for kind in ("cylinder", "plate", "dome"):
        solid = stamp_organic_relief_onto_surface(
            donor,
            target_kind=kind,
            relief_depth_mm=2.6,
            base_thickness_mm=3.0,
            radius_mm=22.0,
            height_mm=80.0,
            width_mm=60.0,
            dome_bow_mm=12.0,
            grid_u=48,
            grid_v=36,
        )
        assert solid.num_tri() > 500 and solid.volume() > 5_000.0
        out_stl = tmp_path / f"stamped_{kind}.stl"
        export_binary_stl_from_manifold(solid, out_stl)
        qa = audit_prop_stl(out_stl)
        assert qa["open_edges"] == 0, f"{kind} had open edges"
        assert qa["nonmanifold_edges"] == 0, f"{kind} had nonmanifold edges"
        assert qa["islands"] == 1, f"{kind} had {qa['islands']} islands"

