"""
Regression & Unit Tests for AutoLab Surface-Spike QA, Non-Mirrored Yaw Lock,
Island-Drop Guard, and Promoted Clamshell / Minkowski CAD SDK Helpers.
"""

from __future__ import annotations

import warnings
from pathlib import Path

import cv2
import manifold3d as mf
import numpy as np
import pytest
import trimesh
from PIL import Image, ImageDraw

from cosplaydad.cad import core, dfam, parts
from cosplaydad.cad.geom_utils import minkowski_clearance_envelope
from cosplaydad.cad.parts.local_3d_sculpt import choose_nonmirrored_front_yaw
from cosplaydad.cad.parts.print_assembly import (
    find_y0_interior_spots,
    lego_flat_hex_alignment_pin,
    lego_hex_pin_socket_y,
)
from cosplaydad.cad.stl_io import (
    audit_dfam_part,
    audit_prop_stl,
    audit_surface_spikes,
    export_binary_stl_from_manifold,
    export_watertight_stl,
)
from cosplaydad.config import find_drive_root
from cosplaydad.labs.autolab import (
    AutoLabSession,
    compare_stl_orientation_locked,
    compare_stl_to_concept,
)


def _make_spiky_heightmap_stl(out_path: Path) -> Path:
    """
    Build a watertight heightmap-style mesh with sharp sawtooth vertical pixel cliffs
    (matching over-amplified V8 displacement > 12 mm over a thin slab) so `audit_surface_spikes`
    must flag it reliably (`cliff_area_pct > 3.5%`).
    """
    nx, ny = 64, 64
    xs = np.linspace(-30.0, 30.0, nx)
    zs = np.linspace(0.0, 140.0, ny)
    xx, zz = np.meshgrid(xs, zs)

    # Steep stepped plateau with high-frequency jagged sawtooth boundary cliffs!
    mask = (np.abs(xx) < 16.0) & (zz > 20.0) & (zz < 120.0)
    # Add alternating jagged spikes along vertical edge rows/cols
    jagged = ((np.arange(ny)[:, None] + np.arange(nx)[None, :]) % 2 == 0) & mask
    yy = np.where(mask, -18.0, -1.5)
    yy = np.where(jagged & (np.abs(xx) > 10.0), -26.0, yy)
    yy = np.where((np.abs(xx) < 8.0) & ((np.arange(ny)[:, None] % 3) == 0) & mask, -28.0, yy)

    # Top (-Y relief surface) + flat back (+Y = +1.5) closed into a watertight box mesh
    verts_top = np.stack([xx.ravel(), yy.ravel(), zz.ravel()], axis=1)
    verts_bot = np.stack([xx.ravel(), np.full(nx * ny, 1.5), zz.ravel()], axis=1)
    verts = np.vstack([verts_top, verts_bot])
    n_grid = nx * ny

    faces = []
    for r in range(ny - 1):
        for c in range(nx - 1):
            i0 = r * nx + c
            i1 = i0 + 1
            i2 = i0 + nx
            i3 = i2 + 1
            # Top surface (outward normal -Y)
            faces.append([i0, i1, i3])
            faces.append([i0, i3, i2])
            # Bottom surface (outward normal +Y)
            b0, b1, b2, b3 = i0 + n_grid, i1 + n_grid, i2 + n_grid, i3 + n_grid
            faces.append([b0, b3, b1])
            faces.append([b0, b2, b3])

    # Stitch 4 perimeter walls cleanly
    for c in range(nx - 1):
        # r = 0
        t0, t1 = c, c + 1
        b0, b1 = t0 + n_grid, t1 + n_grid
        faces.extend([[t0, b0, b1], [t0, b1, t1]])
        # r = ny - 1
        t0, t1 = (ny - 1) * nx + c, (ny - 1) * nx + c + 1
        b0, b1 = t0 + n_grid, t1 + n_grid
        faces.extend([[t0, t1, b1], [t0, b1, b0]])
    for r in range(ny - 1):
        # c = 0
        t0, t1 = r * nx, (r + 1) * nx
        b0, b1 = t0 + n_grid, t1 + n_grid
        faces.extend([[t0, t1, b1], [t0, b1, b0]])
        # c = nx - 1
        t0, t1 = r * nx + (nx - 1), (r + 1) * nx + (nx - 1)
        b0, b1 = t0 + n_grid, t1 + n_grid
        faces.extend([[t0, b0, b1], [t0, b1, t1]])

    tm = trimesh.Trimesh(vertices=verts, faces=np.asarray(faces, dtype=np.int64), process=True)
    trimesh.repair.fix_normals(tm)
    tm.export(str(out_path))
    return out_path


def _make_asymmetric_hook_concept_and_meshes(tmp_path: Path):
    """Create a strongly asymmetric right-curving hook concept PNG and matching 3D Manifold."""
    # Concept: vertical spine on left-center (X = -20..0), large upper hook arm extending to RIGHT (+X = 0..+55)
    im = Image.new("RGB", (360, 480), (24, 27, 32))
    dr = ImageDraw.Draw(im)
    # Spine
    dr.rectangle([105, 60, 155, 420], fill=(195, 198, 205))
    # Upper right-pointing hook arm
    dr.rectangle([155, 60, 295, 145], fill=(195, 198, 205))
    # Downward right tip
    dr.rectangle([235, 145, 295, 235], fill=(195, 198, 205))
    concept_p = tmp_path / "asym_hook.png"
    im.save(concept_p)

    # Exact matching 3D Manifold in CAD coords (+Z up, +X right, -Y front):
    spine = mf.Manifold.cube([25.0, 22.0, 180.0], center=False).translate([-37.5, -11.0, 0.0])
    arm = mf.Manifold.cube([70.0, 22.0, 42.5], center=False).translate([-12.5, -11.0, 137.5])
    tip = mf.Manifold.cube([30.0, 22.0, 45.0], center=False).translate([27.5, -11.0, 92.5])
    correct = spine + arm + tip
    bb = correct.bounding_box()
    correct = correct.translate([-0.5 * (bb[0] + bb[3]), -0.5 * (bb[1] + bb[4]), -bb[2]])
    flipped = correct.rotate([0.0, 0.0, 180.0])
    return concept_p, correct, flipped


class TestSurfaceSpikeAndIslandGuards:
    def test_audit_surface_spikes_clean_vs_spiky_and_role_exports(self, tmp_path: Path) -> None:
        assert callable(core.audit_surface_spikes)
        assert callable(core.minkowski_clearance_envelope)

        # 1. Clean cube & cylinder MUST pass with ~0% cliffs
        clean_stl = tmp_path / "clean_prop.stl"
        cyl = mf.Manifold.cylinder(160.0, 22.0, 18.0, circular_segments=48)
        export_binary_stl_from_manifold(cyl, clean_stl)
        surf_clean = audit_surface_spikes(clean_stl)
        assert surf_clean["surface_clean"] is True
        assert surf_clean["cliff_area_pct"] < 1.0
        qa_clean = audit_prop_stl(clean_stl)
        assert qa_clean["qa_pass"] is True
        assert qa_clean["surface_clean"] is True

        # 2. Spiky jagged heightmap cliff mesh MUST fail audit_surface_spikes AND audit_prop_stl!
        spiky_stl = _make_spiky_heightmap_stl(tmp_path / "spiky_heightmap.stl")
        surf_spiky = audit_surface_spikes(spiky_stl)
        assert surf_spiky["surface_clean"] is False
        assert surf_spiky["cliff_area_pct"] > 3.5
        qa_spiky = audit_prop_stl(spiky_stl)
        assert qa_spiky["surface_clean"] is False
        assert qa_spiky["qa_pass"] is False
        assert any("surface_cliff_spikes" in iss for iss in qa_spiky["issues"])

        # 3. Optional real Drive regression check on Soraka R08 (spiky) vs R09 (glass-smooth)
        drive = find_drive_root()
        if drive is not None:
            r08 = (
                drive
                / "05_Concept_Vault_And_Lookbooks"
                / "AutoLab_Spirit_Blossom_Soraka_Staff"
                / "head_session"
                / "01_Rounds"
                / "R08"
                / "Soraka_HeadBody_R08.stl"
            )
            r09 = (
                drive
                / "05_Concept_Vault_And_Lookbooks"
                / "AutoLab_Spirit_Blossom_Soraka_Staff"
                / "head_session"
                / "01_Rounds"
                / "R09"
                / "Soraka_HeadBody_R09.stl"
            )
            if r08.is_file() and r09.is_file():
                s8 = audit_surface_spikes(r08)
                s9 = audit_surface_spikes(r09)
                assert s8["surface_clean"] is False and s8["cliff_area_pct"] > 5.0
                assert s9["surface_clean"] is True and s9["cliff_area_pct"] < 1.0

    def test_export_watertight_stl_warns_when_dropping_major_island(self, tmp_path: Path) -> None:
        main_body = mf.Manifold.cube([40.0, 40.0, 40.0], center=True)
        moving_ring = mf.Manifold.cube([16.0, 16.0, 16.0], center=True).translate([60.0, 0.0, 0.0])
        two_body = main_body + moving_ring

        # keep_largest_island=True must emit loud RuntimeWarning when dropping >1% volume!
        out_drop = tmp_path / "dropped.stl"
        with pytest.warns(RuntimeWarning, match="dropped"):
            export_watertight_stl(two_body, out_drop, keep_largest_island=True)
        qa_drop = audit_prop_stl(out_drop, height_range_mm=(10.0, 200.0))
        assert qa_drop["islands"] == 1

        # keep_largest_island=False preserves both bodies silently
        out_keep = tmp_path / "kept.stl"
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            export_watertight_stl(two_body, out_keep, keep_largest_island=False)
        assert not any(issubclass(w.category, RuntimeWarning) for w in caught)
        mesh_keep = trimesh.load_mesh(str(out_keep), force="mesh", process=True)
        assert len(mesh_keep.split(only_watertight=False)) == 2

        # Tiny <1% dust mote dropped silently (no false alarm!)
        dust_body = main_body + mf.Manifold.cube([1.0, 1.0, 1.0], center=True).translate([60.0, 0.0, 0.0])
        out_dust = tmp_path / "dust.stl"
        with warnings.catch_warnings(record=True) as caught_dust:
            warnings.simplefilter("always")
            export_watertight_stl(dust_body, out_dust, keep_largest_island=True)
        assert not any(issubclass(w.category, RuntimeWarning) for w in caught_dust)

    def test_autolab_session_fails_closed_on_spiky_surface(self, tmp_path: Path) -> None:
        concept, correct, _ = _make_asymmetric_hook_concept_and_meshes(tmp_path)
        clean_stl = tmp_path / "r1_clean.stl"
        export_binary_stl_from_manifold(correct, clean_stl)
        spiky_stl = _make_spiky_heightmap_stl(tmp_path / "r2_spiky.stl")

        sess = AutoLabSession(tmp_path / "sess", asset_id="spike_guard_test", concept_img=concept, domain="weapon")
        m1 = sess.evaluate_round("R1", clean_stl, skip_render=True, existing_ortho_clay=concept, existing_audit_sheet=concept)
        assert m1["surface_clean"] is True
        sess.record_baseline("R1", m1, technique="parametric", judge_score=7.5)

        with pytest.warns(RuntimeWarning, match="surface spike audit FAILED"):
            m2 = sess.evaluate_round("R2", spiky_stl, skip_render=True, existing_ortho_clay=concept, existing_audit_sheet=concept)
        assert m2["surface_clean"] is False
        assert m2["cliff_area_pct"] > 3.5

        blind = sess.compose_blind_ab("R1_vs_R2", "R1", m1, "R2", m2, seed=11)
        r2_ltr = blind["key"]["reverse"]["R2"]
        r1_ltr = blind["key"]["reverse"]["R1"]
        # Even if both Flash and Pro judges unanimously praise the spiky mesh from wide thumbnails,
        # AutoLab MUST FAIL CLOSED and REVERT!
        v_spiky_wins = {"winner": r2_ltr, "margin": "DECISIVE", "scores": {r2_ltr: 8.8, r1_ltr: 7.4}}
        dec = sess.record_duel_decision(
            "R2",
            challenger_metrics=m2,
            champion_metrics=m1,
            blind_key=blind["key"],
            flash_verdict=v_spiky_wins,
            pro_verdict=v_spiky_wins,
            hypothesis="Over-amplified heightmap",
            technique="spiky_v8",
        )
        assert dec["gate"]["decision"] == "REVERT"
        assert sess.get_champion()["round_id"] == "R1"


class TestPromotedCadSdkHelpers:
    def test_minkowski_clearance_envelope_zero_clash_around_sharp_hex_corners(self) -> None:
        # Build a faceted hexagonal ring passing through a solid housing bail
        outer = mf.Manifold.cylinder(10.0, 26.0, 26.0, circular_segments=6).translate([0.0, 0.0, -5.0])
        inner = mf.Manifold.cylinder(14.0, 18.0, 18.0, circular_segments=6).translate([0.0, 0.0, -7.0])
        hex_ring = (outer - inner).rotate([90.0, 0.0, 0.0])  # lies in XZ plane

        # Solid housing block wrapping right around the upper hex corner!
        housing = mf.Manifold.cube([34.0, 22.0, 28.0], center=True).translate([0.0, 0.0, 22.0])
        assert (housing ^ hex_ring).volume() > 100.0  # Initially clashing!

        env = minkowski_clearance_envelope(hex_ring, clearance_mm=1.8)
        housing_cleared = housing - env
        assert (housing_cleared ^ hex_ring).volume() == 0.0
        # Even after shifting the ring +/-1.0 mm in axial & diagonal directions, ZERO clash!
        for shift in ([1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, -1.0], [0.7, 0.7, 0.7], [-0.7, -0.7, 0.7]):
            assert (housing_cleared ^ hex_ring.translate(shift)).volume() == 0.0

    def test_lego_flat_hex_alignment_pin_and_socket_dfam_pass(self, tmp_path: Path) -> None:
        assert callable(parts.lego_flat_hex_alignment_pin)
        assert callable(parts.lego_hex_pin_socket_y)
        assert callable(dfam.print_assembly.lego_flat_hex_alignment_pin)

        pin = lego_flat_hex_alignment_pin(length_mm=17.4, r_hex_mm=3.50, chamfer_mm=1.0, flat_pad_trim_mm=0.25)
        pin_stl = tmp_path / "flat_hex_pin.stl"
        export_binary_stl_from_manifold(pin, pin_stl)

        rep = audit_dfam_part(pin_stl)
        assert rep["qa_pass"] is True
        assert rep["is_closed_manifold"] is True
        assert rep["overhang_gt52_pct"] == 0.0
        assert rep["z0_area_mm2"] >= 45.0
        assert abs(rep["min_z_mm"]) < 0.05

        # Verify pin aligns cleanly inside matching Y-axis socket with full radial clearance
        bb = pin.bounding_box()
        pin_centered = pin.translate([0.0, 0.0, -0.5 * (bb[2] + bb[5])])
        sock = lego_hex_pin_socket_y(0.0, 0.0, depth_y=9.4, r_hex_mm=3.72)
        assert sock.volume() > pin_centered.volume()
        assert (pin_centered - sock).volume() == 0.0

    def test_find_y0_interior_spots_avoids_bore_and_stays_inside_solid(self) -> None:
        assert callable(parts.find_y0_interior_spots)
        # Y <= 0 front clamshell half (160 x 14 x 120 mm) with central Ø20 mm dowel bore
        plate = mf.Manifold.cube([160.0, 14.0, 120.0], center=False).translate([-80.0, -14.0, 0.0])
        bore = mf.Manifold.cylinder(140.0, 10.0, 10.0, circular_segments=32).translate([0.0, 0.0, -10.0])
        half_front = plate - bore

        spots = find_y0_interior_spots(
            half_front,
            min_margin_mm=12.0,
            n_spots=3,
            min_spacing_mm=34.0,
            depth_check_mm=9.5,
            exclude_x_band=(-16.0, 16.0),
        )
        assert len(spots) >= 2
        for cx, cz, clr in spots:
            assert clr >= 12.0
            assert abs(cx) > 24.0  # Strictly clear of [-16, +16] excluded bore band by >= min_margin!
            assert 12.0 <= cz <= 108.0
            # Verify a 9.4 mm deep Y-socket cut at (cx, cz) sits 100% inside the front half!
            sock_front = lego_hex_pin_socket_y(cx, cz, depth_y=9.4) ^ mf.Manifold.cube(
                [300.0, 40.0, 300.0], center=False
            ).translate([-150.0, -40.0, -50.0])
            assert (sock_front - half_front).volume() == 0.0

        # Check minimum pairwise spacing respected
        for i in range(len(spots)):
            for j in range(i + 1, len(spots)):
                dist = float(np.hypot(spots[i][0] - spots[j][0], spots[i][1] - spots[j][1]))
                assert dist >= 33.0

    def test_rot_matrix_z_to_axis_and_foundry_mark_plus_y_depth(self) -> None:
        from cosplaydad.cad.parts.print_assembly import _rot_matrix_z_to_axis, apply_foundry_mark_to_flat_face

        expected = {
            "+z": [0.0, 0.0, 1.0],
            "-z": [0.0, 0.0, -1.0],
            "+x": [1.0, 0.0, 0.0],
            "-x": [-1.0, 0.0, 0.0],
            "+y": [0.0, 1.0, 0.0],
            "-y": [0.0, -1.0, 0.0],
        }
        for ax, vec in expected.items():
            R = _rot_matrix_z_to_axis(ax)
            assert np.allclose(R[:3, :3] @ np.array([0.0, 0.0, 1.0]), vec, atol=1e-6), f"Wrong +Z map for {ax}"
            assert np.isclose(np.linalg.det(R[:3, :3]), 1.0, atol=1e-6), f"Non-right-handed matrix for {ax}"

        # Stamping face_normal="+y" onto a Y<=0 clamshell front half must deboss ONLY <= 0.65 mm deep
        # (NEVER plunge the 1.6 mm air-block backward into the solid!)
        slab = mf.Manifold.cube([60.0, 12.0, 60.0], center=False).translate([-30.0, -12.0, 0.0])
        marked = apply_foundry_mark_to_flat_face(
            slab, center_xyz=(0.0, 0.0, 30.0), face_normal="+y", shield_width_mm=22.0, max_depth_mm=0.60, grid_step_mm=0.25
        )
        vol_removed = slab.volume() - marked.volume()
        # Clean V-groove text/shield removes ~60-140 mm^3; inverted 1.6 mm air-block would remove > 850 mm^3!
        assert 20.0 < vol_removed < 250.0, f"Unexpected Foundry Mark removed volume: {vol_removed:.1f} mm^3"

    def test_auto_orient_for_bambu_preserves_dead_flat_bottom_face(self) -> None:
        from cosplaydad.cad.parts.print_assembly import auto_orient_for_bambu

        # Y<=0 clamshell with a curved horizontal bore right on Y=0 (exact scenario that broke trimesh.repair!)
        body = mf.Manifold.cube([140.0, 24.0, 140.0], center=False).translate([-70.0, -24.0, 0.0])
        bore = mf.Manifold.cylinder(160.0, 9.825, 9.825, circular_segments=48).translate([0.0, 0.0, -10.0])
        half = body - bore
        opt = auto_orient_for_bambu(half, name="flat_clamshell", forced_euler_deg=(-90.0, 0.0, 6.0), preset_override="zero_support")
        mm = opt["manifold"].to_mesh()
        tm = trimesh.Trimesh(mm.vert_properties[:, :3], mm.tri_verts, process=False)
        fn, ar, fz = tm.face_normals, tm.area_faces, tm.vertices[tm.faces, 2]
        down = fn[:, 2] < -0.996
        on_bed = down & (fz.max(axis=1) <= 0.02) & (fz.min(axis=1) >= -0.02)
        hover = down & (~on_bed) & (fz.mean(axis=1) > 0.02) & (fz.mean(axis=1) <= 0.50)
        assert float(ar[on_bed].sum()) > 15_000.0
        assert float(ar[hover].sum()) == 0.0, f"auto_orient_for_bambu tented bottom face by {ar[hover].sum():.1f} mm^2!"


class TestNonMirroredOrientationLock:
    def test_orientation_locked_vs_mirrored_warning_and_choose_yaw(self, tmp_path: Path) -> None:
        concept, correct, flipped = _make_asymmetric_hook_concept_and_meshes(tmp_path)
        stl_ok = tmp_path / "hook_ok.stl"
        stl_flip = tmp_path / "hook_flip.stl"
        export_binary_stl_from_manifold(correct, stl_ok)
        export_binary_stl_from_manifold(flipped, stl_flip)

        # Default allow_mirror_x=True warns loudly when it flips X to rescue IoU
        with pytest.warns(UserWarning, match="mirrored"):
            m_mir = compare_stl_to_concept(stl_flip, concept, out_diff_img=tmp_path / "mir_diff.jpg")
        assert m_mir["mirrored_x"] is True
        assert m_mir["silhouette_iou"] > 80.0
        assert (tmp_path / "mir_diff.jpg").is_file()

        # Orientation-locked check (`allow_mirror_x=False`) exposes the 180-deg flip decisively!
        m_ok = compare_stl_orientation_locked(stl_ok, concept)
        m_bad = compare_stl_orientation_locked(stl_flip, concept)
        assert m_ok["mirrored_x"] is False
        assert m_bad["mirrored_x"] is False
        assert m_ok["silhouette_iou"] > 80.0
        assert m_ok["silhouette_iou"] - m_bad["silhouette_iou"] > 20.0

        # choose_nonmirrored_front_yaw recovers the exact yaw from a glTF-oriented mesh!
        # Put `flipped` back into glTF Y-up convention by rotating Rx(-90) so rot_z=180 recovers `correct`!
        raw_backwards_glb = tmp_path / "raw_backwards.glb"
        m_gltf = flipped.rotate([-90.0, 0.0, 0.0]).to_mesh()
        tm_raw = trimesh.Trimesh(
            vertices=np.asarray(m_gltf.vert_properties[:, :3], dtype=np.float64),
            faces=np.asarray(m_gltf.tri_verts, dtype=np.int64),
            process=False,
        )
        tm_raw.export(str(raw_backwards_glb))

        solid_best, best_yaw, info = choose_nonmirrored_front_yaw(
            raw_backwards_glb,
            concept,
            target_height_mm=180.0,
            rot_x_deg=90.0,
            candidate_yaws=(0.0, 180.0),
        )
        assert info["is_asymmetric"] is True
        assert best_yaw == 180.0
        assert info["winner_margin_pct"] > 15.0
        assert solid_best.volume() > 1000.0

    def test_weapon_pipeline_warns_above_8mm_relief_depth(self, tmp_path: Path, monkeypatch) -> None:
        from cosplaydad.labs.autolab import pipelines

        assert pipelines.WeaponPipelineConfig().relief_depth_mm <= 8.0

        # Trigger warning immediately upon entering build_weapon_from_concept and short-circuit before heavy work
        def _stop_after_warning(*args, **kwargs):
            raise RuntimeError("SHORT_CIRCUIT_AFTER_WARNING")

        monkeypatch.setattr(pipelines, "extract_concept_blueprint", _stop_after_warning)
        with pytest.warns(UserWarning, match="8.0 mm V8 heightmap ceiling"):
            with pytest.raises(RuntimeError, match="SHORT_CIRCUIT_AFTER_WARNING"):
                pipelines.build_weapon_from_concept(
                    concept_img=tmp_path / "dummy.png",
                    out_stl=tmp_path / "out.stl",
                    work_dir=tmp_path / "work",
                    cfg=pipelines.WeaponPipelineConfig(relief_depth_mm=12.5),
                )

