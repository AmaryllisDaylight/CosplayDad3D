"""Tests for Phase 1 AutoLab / CAD Core Refactor:
- Re-entrant GPU lock (`cosplaydad.cad.gpu_lock`)
- Canonical STL IO (`cosplaydad.cad.stl_io`)
- Public mesh filters & geometry utilities (`cosplaydad.cad.mesh_filters`, `geom_utils`)
- Lower-layer `concept_mask` (`cosplaydad.cad.concept_mask`)
- PEP 562 lazy loading in `cosplaydad.cad.parts`
- Zero upward layer inversions (`cosplaydad/cad/` -> `cosplaydad/labs/autolab/`)
- Fail-closed `unshuffle_and_decide` + Dual-Tier `decide_dual_tier` consensus gate
"""

from __future__ import annotations

import ast
import json
import subprocess
import sys
from pathlib import Path

import cv2
import manifold3d as mf
import numpy as np
from PIL import Image

from cosplaydad.cad.concept_mask import extract_concept_mask
from cosplaydad.cad.geom_utils import (
    basis_from_vec,
    batch_diff,
    batch_union,
    loft_rings_manifold,
    mirror_x,
    mirror_z,
    smoothstep,
)
from cosplaydad.cad.gpu_lock import acquire_blender_gpu_lock
from cosplaydad.cad.mesh_filters import (
    apply_concave_junction_fillet,
    bilateral_normal_mesh_filter,
    compute_vertex_normals,
    detect_concave_boolean_junctions,
    taubin_smooth_masked,
)
from cosplaydad.cad.stl_io import (
    audit_prop_stl,
    export_binary_stl_from_manifold,
    export_watertight_stl,
)
from cosplaydad.labs.autolab import decide_dual_tier, unshuffle_and_decide


def test_gpu_lock_reentrant_and_stale_recovery(tmp_path: Path) -> None:
    lock_file = tmp_path / "phase1_gpu.lock"

    # Normal + nested re-entrant acquisition in the same process must NOT deadlock
    with acquire_blender_gpu_lock(timeout_s=3.0, lock_path=lock_file) as outer:
        assert outer == lock_file
        assert lock_file.is_file()
        with acquire_blender_gpu_lock(timeout_s=1.0, lock_path=lock_file) as inner:
            assert inner == lock_file
            assert lock_file.is_file()
        # Still held by outer lock!
        assert lock_file.is_file()
    # Released on outermost exit
    assert not lock_file.exists()

    # Stale lock recovery (non-existent PID)
    lock_file.write_text("99999999\n0.0\n", encoding="ascii")
    with acquire_blender_gpu_lock(timeout_s=3.0, poll_s=0.05, lock_path=lock_file):
        assert lock_file.is_file()
    assert not lock_file.exists()


def test_stl_io_canonical_export_and_audit(tmp_path: Path) -> None:
    box = mf.Manifold.cube([40.0, 20.0, 150.0], center=True).translate([5.0, -3.0, 75.0])
    out1 = tmp_path / "canon_centered.stl"
    export_watertight_stl(box, out1, ground_z=True, center_xy=True)
    qa1 = audit_prop_stl(out1)
    assert qa1["qa_pass"] is True
    assert qa1["open_edges"] == 0
    assert qa1["nonmanifold_edges"] == 0
    assert qa1["degenerate_tris"] == 0
    assert qa1["islands"] == 1

    out2 = tmp_path / "canon_world.stl"
    export_binary_stl_from_manifold(box, out2)
    qa2 = audit_prop_stl(out2)
    assert qa2["qa_pass"] is True
    assert qa2["is_closed_manifold"] is True


def test_mesh_filters_and_geom_utils_public_api() -> None:
    a = mf.Manifold.cube([20.0, 20.0, 20.0], center=True)
    b = mf.Manifold.cube([12.0, 12.0, 12.0], center=True).translate([10.0, 0.0, 10.0])
    u = batch_union([a, b])
    assert u.volume() > a.volume()
    c = batch_diff(u, [mf.Manifold.cube([4.0, 4.0, 4.0], center=True)])
    assert c.volume() < u.volume()
    assert abs(mirror_x(b).volume() - b.volume()) < 1e-2
    assert abs(mirror_z(b, z_pivot=5.0).volume() - b.volume()) < 1e-2

    t, bi, n = basis_from_vec(np.array([0.3, 0.4, 0.866]))
    assert np.isclose(np.linalg.norm(t), 1.0)
    assert abs(float(np.dot(t, bi))) < 1e-6
    assert abs(float(np.dot(t, n))) < 1e-6
    assert np.isclose(smoothstep(0.0, 10.0, 5.0), 0.5)
    assert np.allclose(smoothstep(0.0, 10.0, np.array([0.0, 5.0, 10.0])), [0.0, 0.5, 1.0])

    # Loft two squares into a watertight prism
    r0 = np.array([[-10, -10, 0], [10, -10, 0], [10, 10, 0], [-10, 10, 0]], dtype=np.float64)
    r1 = r0 + np.array([0.0, 0.0, 25.0])
    prism = loft_rings_manifold([r0, r1])
    assert prism.status() == mf.Error.NoError
    assert abs(prism.volume() - 10_000.0) < 5.0

    # Mesh filters
    m = u.to_mesh()
    v = np.asarray(m.vert_properties[:, :3], dtype=np.float64)
    f = np.asarray(m.tri_verts, dtype=np.int64)
    vn = compute_vertex_normals(v, f)
    assert vn.shape == v.shape
    mask = detect_concave_boolean_junctions(v, f, concave_deg=25.0)
    assert mask.shape == (len(v),)
    v_b = bilateral_normal_mesh_filter(v, f, np.ones(len(v), dtype=np.float32), normal_iters=1, vertex_iters=2)
    assert v_b.shape == v.shape
    v_t = taubin_smooth_masked(v, f, mask, iters=1)
    assert v_t.shape == v.shape
    filleted = apply_concave_junction_fillet(u, concave_deg=25.0, taubin_iters=1)
    assert filleted.status() == mf.Error.NoError


def test_concept_mask_in_cad_layer(tmp_path: Path) -> None:
    img = np.full((320, 240, 3), 24, dtype=np.uint8)
    cv2.rectangle(img, (60, 40), (180, 280), (180, 185, 195), -1)
    cv2.rectangle(img, (95, 110), (145, 200), (24, 24, 24), -1)
    p = tmp_path / "concept.png"
    Image.fromarray(img).save(p)
    res = extract_concept_mask(p, canvas_h=360, canvas_w=270)
    assert res["true_mask"].sum() > 0
    assert res["outer_mask"].sum() >= res["true_mask"].sum()
    assert res["void_mask"].sum() > 0


def test_parts_package_is_lazy_loaded_and_all_exports_resolve() -> None:
    # 1. Verify bare import of `cosplaydad.cad.parts` + `acquire_blender_gpu_lock` is fast and lazy
    probe = r"""
import json, sys, time
t0 = time.perf_counter()
import cosplaydad.cad.parts as parts
t1 = time.perf_counter()
_ = parts.acquire_blender_gpu_lock
t2 = time.perf_counter()
loaded_heavy = [
    m for m in (
        "cosplaydad.cad.parts.shields",
        "cosplaydad.cad.parts.arcane_botanical",
        "cosplaydad.cad.parts.wearable_armor",
        "cosplaydad.cad.parts.selective_finish",
        "cosplaydad.cad.parts.print_assembly",
        "pymeshlab",
    )
    if m in sys.modules
]
print(json.dumps({
    "import_parts_ms": round((t1 - t0) * 1000.0, 1),
    "resolve_lock_ms": round((t2 - t1) * 1000.0, 1),
    "loaded_heavy": loaded_heavy,
}))
"""
    res = subprocess.run([sys.executable, "-c", probe], capture_output=True, text=True, check=True)
    data = json.loads(res.stdout.strip().splitlines()[-1])
    assert data["loaded_heavy"] == [], f"Eagerly loaded heavy modules: {data['loaded_heavy']}"
    assert data["import_parts_ms"] < 1500.0, f"Lazy parts import too slow: {data['import_parts_ms']} ms"

    # 2. Verify every symbol in `__all__` resolves cleanly via lazy `__getattr__`
    import cosplaydad.cad.parts as parts

    for sym in parts.__all__:
        assert getattr(parts, sym) is not None, f"Failed lazy resolve for {sym}"


def test_zero_layer_inversions_in_cad_layer() -> None:
    repo_root = Path(__file__).resolve().parents[1]
    cad_root = repo_root / "cosplaydad" / "cad"
    inversions = []
    for py in sorted(cad_root.rglob("*.py")):
        if "__pycache__" in py.parts:
            continue
        tree = ast.parse(py.read_text(encoding="utf-8", errors="ignore"))
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and node.module and "labs.autolab" in node.module:
                inversions.append(f"{py.relative_to(repo_root)} -> {node.module}")
            elif isinstance(node, ast.Import):
                for alias in node.names:
                    if "labs.autolab" in alias.name:
                        inversions.append(f"{py.relative_to(repo_root)} -> {alias.name}")
    assert inversions == [], f"Upward layer inversions found in cosplaydad/cad/: {inversions}"


def test_judge_fail_closed_and_dual_tier_consensus() -> None:
    ab_key = {"options": {"A": "R02", "B": "R01"}}
    metrics = {
        "R01": {"silhouette_iou": 94.0, "composite_interior_score": 50.0},
        "R02": {"silhouette_iou": 95.8, "composite_interior_score": 56.0},
    }
    qa_pass = {"R01": {"qa_pass": True}, "R02": {"qa_pass": True}}

    # 1. Fail-closed when challenger QA entry is MISSING!
    verdict_missing = unshuffle_and_decide(
        judge_json={"winner": "A", "margin": "DECISIVE", "scores": {"A": 8.6, "B": 7.5}},
        ab_key=ab_key,
        metrics_by_id=metrics,
        qa_by_id={"R01": {"qa_pass": True}},  # R02 omitted!
        champion_id="R01",
    )
    assert verdict_missing["decision"] == "REVERT"
    assert verdict_missing["new_champion"] == "R01"
    assert "MISSING" in verdict_missing["reason"]

    # 2. TIE broken by Interior CV gain when Silhouette IoU didn't jump +1.5%
    metrics_int = {
        "R01": {"silhouette_iou": 95.0, "composite_interior_score": 48.0},
        "R02": {"silhouette_iou": 95.2, "composite_interior_score": 53.5},
    }
    verdict_tie_int = unshuffle_and_decide(
        judge_json={"winner": "TIE", "margin": "NONE", "scores": {"A": 8.0, "B": 8.0}},
        ab_key=ab_key,
        metrics_by_id=metrics_int,
        qa_by_id=qa_pass,
        champion_id="R01",
    )
    assert verdict_tie_int["decision"] == "KEEP"
    assert verdict_tie_int["new_champion"] == "R02"

    # 3. Dual-tier unanimous KEEP
    flash_win = {"winner": "A", "margin": "DECISIVE", "scores": {"A": 8.5, "B": 7.6}, "top_3_defects_vs_target": ["f1"]}
    pro_win = {"winner": "A", "margin": "DECISIVE", "scores": {"A": 8.2, "B": 7.4}, "top_3_defects_vs_target": ["p1"]}
    dt_unam = decide_dual_tier(flash_win, pro_win, ab_key, metrics, qa_pass, champion_id="R01")
    assert dt_unam["decision"] == "KEEP"
    assert dt_unam["consensus"] == "UNANIMOUS_KEEP"
    assert dt_unam["new_champion"] == "R02"
    assert dt_unam["top_3_defects"][0] == "p1"

    # 4. Dual-tier Flash-only win (Pro holds champion) -> SPLIT_REVERT
    pro_hold = {"winner": "B", "margin": "SLIGHT", "scores": {"A": 7.5, "B": 7.8}}
    dt_flash_only = decide_dual_tier(flash_win, pro_hold, ab_key, metrics, qa_pass, champion_id="R01")
    assert dt_flash_only["decision"] == "REVERT"
    assert dt_flash_only["consensus"] == "SPLIT_REVERT"
    assert dt_flash_only["new_champion"] == "R01"

    # 5. Dual-tier Pro DECISIVE win + Flash TIE -> KEEP
    flash_tie = {"winner": "TIE", "margin": "NONE", "scores": {"A": 8.0, "B": 8.0}}
    dt_pro_over_tie = decide_dual_tier(
        flash_tie,
        pro_win,
        ab_key,
        {"R01": {"silhouette_iou": 95.0}, "R02": {"silhouette_iou": 95.1}},
        qa_pass,
        champion_id="R01",
    )
    assert dt_pro_over_tie["decision"] == "KEEP"
    assert dt_pro_over_tie["consensus"] == "PRO_DECISIVE_OVER_FLASH_TIE"

    # 6. Dual-tier Pro DECISIVE win vs Flash hold: KEEP if CV confirms, REVERT if CV doesn't
    flash_hold = {"winner": "B", "margin": "SLIGHT", "scores": {"A": 7.8, "B": 8.0}}
    dt_pro_cv = decide_dual_tier(flash_hold, pro_win, ab_key, metrics, qa_pass, champion_id="R01")
    assert dt_pro_cv["decision"] == "KEEP"
    assert dt_pro_cv["consensus"] == "PRO_DECISIVE_CV_CONFIRMED"

    dt_pro_nocv = decide_dual_tier(
        flash_hold,
        pro_win,
        ab_key,
        {"R01": {"silhouette_iou": 95.0}, "R02": {"silhouette_iou": 95.1}},
        qa_pass,
        champion_id="R01",
    )
    assert dt_pro_nocv["decision"] == "REVERT"
    assert dt_pro_nocv["consensus"] == "SPLIT_REVERT"

    # 7. Dual-tier unanimous visual win MUST still fail-closed when QA missing!
    dt_noqa = decide_dual_tier(flash_win, pro_win, ab_key, metrics, {"R01": {"qa_pass": True}}, champion_id="R01")
    assert dt_noqa["decision"] == "REVERT"
    assert dt_noqa["new_champion"] == "R01"

    # 8. Malformed / empty judge JSON MUST fail closed even when CV Sil-IoU jumped +1.8%!
    v_empty = unshuffle_and_decide({}, ab_key, metrics, qa_pass, champion_id="R01")
    assert v_empty["decision"] == "REVERT"
    assert v_empty["blind_winner_id"] == "INVALID"
    assert v_empty["new_champion"] == "R01"

    v_bad = unshuffle_and_decide({"winner": "OPTION Z", "scores": {"A": 9.0, "B": 5.0}}, ab_key, metrics, qa_pass, champion_id="R01")
    assert v_bad["decision"] == "REVERT"
    assert v_bad["blind_winner_id"] == "INVALID"

    # 9. "OPTION B" / "Option A" prefixes normalize cleanly (champion win must NOT coerce to TIE!)
    v_opt_champ = unshuffle_and_decide(
        {"winner": "OPTION B", "margin": "DECISIVE", "scores": {"OPTION A": 5.0, "OPTION B": 9.0}},
        ab_key,
        metrics,
        qa_pass,
        champion_id="R01",
    )
    assert v_opt_champ["blind_winner_letter"] == "B"
    assert v_opt_champ["blind_winner_id"] == "R01"
    assert v_opt_champ["decision"] == "REVERT"
    assert v_opt_champ["scores_by_id"]["R01"] == 9.0
    assert v_opt_champ["scores_by_id"]["R02"] == 5.0

    v_opt_chal = unshuffle_and_decide(
        {"winner": "Option A", "margin": "DECISIVE", "scores": {"Option A": 8.8, "Option B": 7.2}},
        ab_key,
        metrics,
        qa_pass,
        champion_id="R01",
    )
    assert v_opt_chal["blind_winner_id"] == "R02"
    assert v_opt_chal["decision"] == "KEEP"
    assert v_opt_chal["new_champion"] == "R02"

    # 10. Dual-tier explicit double-TIE + CV gain must NOT be falsely labeled UNANIMOUS_KEEP!
    pro_tie = {"winner": "TIE", "margin": "NONE", "scores": {"A": 8.0, "B": 8.0}}
    dt_dual_tie = decide_dual_tier(flash_tie, pro_tie, ab_key, metrics, qa_pass, champion_id="R01")
    assert dt_dual_tie["decision"] == "KEEP"
    assert dt_dual_tie["consensus"] == "DUAL_TIE_CV_KEEP"
    assert dt_dual_tie["new_champion"] == "R02"

    # 11. Dual-tier where either judge returns malformed/empty JSON MUST fail closed!
    dt_malformed = decide_dual_tier({}, pro_win, ab_key, metrics, qa_pass, champion_id="R01")
    assert dt_malformed["decision"] == "REVERT"
    assert dt_malformed["consensus"] == "INVALID_JUDGE_REVERT"
    assert dt_malformed["new_champion"] == "R01"


def test_gpu_lock_thread_serialization_and_no_leak(tmp_path: Path) -> None:
    import threading
    import time
    import pytest

    lock_file = tmp_path / "mt_gpu.lock"
    active = 0
    max_active = 0
    completed = 0
    state_lock = threading.Lock()
    t1_entered = threading.Event()

    def worker(hold_s: float, is_first: bool) -> None:
        nonlocal active, max_active, completed
        with acquire_blender_gpu_lock(timeout_s=5.0, poll_s=0.05, lock_path=lock_file):
            with state_lock:
                active += 1
                max_active = max(max_active, active)
            if is_first:
                t1_entered.set()
            assert lock_file.is_file()
            time.sleep(hold_s)
            with state_lock:
                active -= 1
                completed += 1

    t1 = threading.Thread(target=worker, args=(0.25, True))
    t2 = threading.Thread(target=worker, args=(0.05, False))
    t1.start()
    assert t1_entered.wait(timeout=2.0)
    t2.start()
    t1.join(timeout=5.0)
    t2.join(timeout=5.0)

    assert completed == 2
    assert max_active == 1, "Two threads entered the GPU lock concurrently!"
    assert not lock_file.exists(), "GPU lock file leaked on disk after both threads exited!"

    # Verify timeout on contending thread does NOT corrupt/unlink the holder's lock file
    hold_done = threading.Event()
    holder_in = threading.Event()

    def holder() -> None:
        with acquire_blender_gpu_lock(timeout_s=3.0, lock_path=lock_file):
            holder_in.set()
            hold_done.wait(timeout=2.0)

    th = threading.Thread(target=holder)
    th.start()
    assert holder_in.wait(timeout=2.0)
    try:
        with pytest.raises(TimeoutError):
            with acquire_blender_gpu_lock(timeout_s=0.1, poll_s=0.02, lock_path=lock_file):
                pass
        assert lock_file.is_file()
    finally:
        hold_done.set()
        th.join(timeout=3.0)
    assert not lock_file.exists()


def test_audit_stl_watertight_rejects_empty_and_truncated_stls(tmp_path: Path) -> None:
    import struct
    from cosplaydad.cad.mesh_qa import audit_stl_watertight

    # 1. 0-triangle binary STL must FAIL watertightness
    p_empty = tmp_path / "empty.stl"
    p_empty.write_bytes(b"\x00" * 80 + struct.pack("<I", 0))
    qa_empty = audit_stl_watertight(p_empty)
    assert qa_empty["triangles"] == 0
    assert qa_empty["is_closed_manifold"] is False

    # 2. Truncated header (<84 bytes) must FAIL watertightness
    p_trunc = tmp_path / "trunc.stl"
    p_trunc.write_bytes(b"short")
    qa_trunc = audit_stl_watertight(p_trunc)
    assert qa_trunc["is_closed_manifold"] is False

    # 3. Declared triangles missing payload bytes must FAIL watertightness
    p_short_body = tmp_path / "short_body.stl"
    p_short_body.write_bytes(b"\x00" * 80 + struct.pack("<I", 10))
    qa_sb = audit_stl_watertight(p_short_body)
    assert qa_sb["is_closed_manifold"] is False


def test_blender_runners_enforce_python_exit_code_1() -> None:
    repo_root = Path(__file__).resolve().parents[1]
    targets = [
        repo_root / "cosplaydad" / "cad" / "render.py",
        repo_root / "cosplaydad" / "cad" / "plate_audit.py",
        repo_root / "cosplaydad" / "cad" / "edge_audit_render.py",
        repo_root / "cosplaydad" / "cad" / "parts" / "hybrid_relief_fusion.py",
    ]
    for path in targets:
        src = path.read_text(encoding="utf-8")
        assert "--python-exit-code" in src, f"Missing --python-exit-code 1 in {path.name}"
    # Verify render.py passes it in BOTH render_stl and render_weapon_batch
    render_src = (repo_root / "cosplaydad" / "cad" / "render.py").read_text(encoding="utf-8")
    assert render_src.count("--python-exit-code") >= 2
