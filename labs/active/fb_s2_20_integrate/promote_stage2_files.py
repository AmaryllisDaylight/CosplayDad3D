#!/usr/bin/env python3
"""
Wave-B Stage-2 File Promotion Script (`fb_s2_20_integrate`)
===========================================================
Promotes all 19 Wave-A champion files across Packs A-E cleanly into their
canonical production locations (`cosplaydad/`, `models/`, `generators/`)
with clean production imports (zero `labs.active` imports, zero Drive writes).
"""

from __future__ import annotations

import ast
import re
import shutil
from pathlib import Path

WS = Path(r"c:\P\CosplayDad3D")
LABS = WS / "labs" / "active"


def _copy_raw(src_rel: str, dst_rel: str) -> Path:
    src = LABS / src_rel
    dst = WS / dst_rel
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)
    return dst


def _write_text(dst_rel: str, content: str) -> Path:
    dst = WS / dst_rel
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text(content, encoding="utf-8")
    return dst


def _promote_pack_a() -> list[Path]:
    promoted: list[Path] = []

    # A1: GrimDad Maker Mark + SVG fallback
    promoted.append(
        _copy_raw(
            "fb_s2_a1_grimdad_mark_and_ip_firewall/grimdad_wordmark_silhouette.svg",
            "cosplaydad/cad/data/grimdad_wordmark_silhouette.svg",
        )
    )
    gmm_txt = (LABS / "fb_s2_a1_grimdad_mark_and_ip_firewall/grimdad_maker_mark.py").read_text(encoding="utf-8")
    gmm_txt = gmm_txt.replace(
        'LOCAL_FALLBACK_SVG = Path(__file__).resolve().parent / "grimdad_wordmark_silhouette.svg"',
        'LOCAL_FALLBACK_SVG = Path(__file__).resolve().parent / "data" / "grimdad_wordmark_silhouette.svg"',
    )
    promoted.append(_write_text("cosplaydad/cad/grimdad_maker_mark.py", gmm_txt))

    # A1: GrimDad IP Firewall + 375-token JSON spec
    promoted.append(
        _copy_raw(
            "fb_s2_a1_grimdad_mark_and_ip_firewall/grimdad_mini_ip_firewall_spec_v1_2.json",
            "cosplaydad/publishing/data/grimdad_mini_ip_firewall_spec_v1_2.json",
        )
    )
    gip_txt = (LABS / "fb_s2_a1_grimdad_mark_and_ip_firewall/grimdad_ip_firewall.py").read_text(encoding="utf-8")
    gip_txt = gip_txt.replace(
        'BUNDLED_SPEC_PATH = Path(__file__).resolve().parent / "grimdad_mini_ip_firewall_spec_v1_2.json"',
        'BUNDLED_SPEC_PATH = Path(__file__).resolve().parent / "data" / "grimdad_mini_ip_firewall_spec_v1_2.json"',
    )
    promoted.append(_write_text("cosplaydad/publishing/grimdad_ip_firewall.py", gip_txt))

    # A2: FDM Presupport Engine -> cosplaydad/cad/fdm_presupport.py
    a2_txt = (LABS / "fb_s2_a2_fdm_presupport_engine/fdm_presupport_forge.py").read_text(encoding="utf-8")
    a2_txt = a2_txt.replace('prog="fdm_presupport_forge"', 'prog="cd3d presupport"')
    promoted.append(_write_text("cosplaydad/cad/fdm_presupport.py", a2_txt))

    # A3: Mini Calibration Plates -> cosplaydad/cad/vector_text.py + cosplaydad/cad/mini_calibration.py
    promoted.append(
        _copy_raw(
            "fb_s2_a3_mini_calibration_plates/vector_text.py",
            "cosplaydad/cad/vector_text.py",
        )
    )
    a3_txt = (LABS / "fb_s2_a3_mini_calibration_plates/mini_calibration_forge.py").read_text(encoding="utf-8")
    a3_txt = re.sub(
        r"try:\s*\n\s*from labs\.active\.fb_s2_a3_mini_calibration_plates\.vector_text import[^\n]+\nexcept ImportError:\s*\n\s*from vector_text import[^\n]+",
        "from cosplaydad.cad.vector_text import build_label_block, build_raised_vector_text, validate_label_text",
        a3_txt,
    )
    # Fallback replacement if formatted across multiple lines
    if "labs.active" in a3_txt:
        a3_txt = a3_txt.replace(
            "from labs.active.fb_s2_a3_mini_calibration_plates.vector_text",
            "from cosplaydad.cad.vector_text",
        )
        a3_txt = a3_txt.replace("from vector_text import", "from cosplaydad.cad.vector_text import")
    promoted.append(_write_text("cosplaydad/cad/mini_calibration.py", a3_txt))

    # A4: Objective Critters canonical builder -> models/terrain/build_grimdad_objective_critters.py
    base_txt = (LABS / "fb_s2_a4_objective_critters_tier_t/grimdad_base_and_mark.py").read_text(encoding="utf-8")
    crit_txt = (LABS / "fb_s2_a4_objective_critters_tier_t/critters_cad.py").read_text(encoding="utf-8")
    # Extract body of grimdad_base_and_mark without its __main__ block
    base_body = base_txt.split('if __name__ == "__main__":')[0].strip()
    # Replace Drive-only PNG loader with offline-safe canonical silhouette loader fallback
    base_body = base_body.replace(
        "from cosplaydad.config import find_drive_root",
        "from cosplaydad.cad.grimdad_maker_mark import _resolve_silhouette_asset, load_grimdad_wordmark_mask\nfrom cosplaydad.config import find_drive_root",
    )
    # Strip docstring & imports header from critters_cad up through `.grimdad_base_and_mark` import
    m_imp = re.search(r"from \.grimdad_base_and_mark import \([^)]+\)\s*", crit_txt, re.S)
    assert m_imp is not None, "Could not locate relative grimdad_base_and_mark import in critters_cad.py"
    crit_after = crit_txt[m_imp.end() :].strip()
    combined_a4 = (
        '#!/usr/bin/env python3\n'
        '"""\n'
        'GrimDad Tier-T Supportless 32mm Objective Critters Pack (`models/terrain/build_grimdad_objective_critters.py`)\n'
        '=============================================================================================================\n'
        'Canonical graduated recipe from ForgeBlitz Stage 2 Pack A4 (`fb_s2_a4_objective_critters_tier_t`, S=98.62).\n'
        'Builds all 5 original support-free 32mm beveled GrimDad familiars (`GD_FAM_C01`..`GD_FAM_C05`) with\n'
        'centered 6.2 x 2.2 mm magnet pockets and full `GrimDad` gothic wordmark underside deboss (NEVER `GD`).\n'
        '"""\n\n'
        'from __future__ import annotations\n\n'
        'import argparse\n'
        'import json\n'
        'import math\n'
        'from dataclasses import dataclass\n'
        'from functools import lru_cache\n'
        'from pathlib import Path\n'
        'from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple\n\n'
        'import manifold3d as mf\n'
        'import numpy as np\n'
        'from PIL import Image\n'
        'from scipy.ndimage import binary_dilation, distance_transform_edt, gaussian_filter\n\n'
        'from cosplaydad.cad.geom_utils import batch_diff, batch_union, loft_rings_manifold\n'
        'from cosplaydad.cad.grimdad_maker_mark import _resolve_silhouette_asset\n'
        'from cosplaydad.cad.parts.organic_sculpt import OrganicSDFScene\n'
        'from cosplaydad.cad.parts.terrain_forge import (\n'
        '    box_xyz,\n'
        '    chamfered_z_prism,\n'
        '    clamp_z0_flat,\n'
        '    ensure_ccw,\n'
        '    extrude_xz_profile,\n'
        '    keep_main_island,\n'
        '    slice_above_z,\n'
        ')\n'
        'from cosplaydad.cad.stl_io import audit_dfam_part, audit_surface_spikes, export_watertight_stl\n'
        'from cosplaydad.config import find_drive_root\n\n'
    )
    # Extract constants & functions from grimdad_base_and_mark starting at BASE_DIAMETER_MM
    idx_base = base_body.index("BASE_DIAMETER_MM = 32.0")
    combined_a4 += base_body[idx_base:] + "\n\n" + crit_after + "\n\n"
    combined_a4 += (
        'def main(argv: Optional[Sequence[str]] = None) -> int:\n'
        '    ap = argparse.ArgumentParser(description="Build GrimDad Tier-T 32mm Objective Critters STLs")\n'
        '    ap.add_argument("--out-dir", type=Path, required=True, help="Output directory for 5 watertight STLs")\n'
        '    args = ap.parse_args(argv)\n'
        '    results = build_and_export_all_critters(args.out_dir)\n'
        '    print(json.dumps([{"code": r["code"], "stl": r["stl_path"], "passed": r["underside"]["passed"]} for r in results], indent=2))\n'
        '    return 0\n\n\n'
        'if __name__ == "__main__":\n'
        '    raise SystemExit(main())\n'
    )
    promoted.append(_write_text("models/terrain/build_grimdad_objective_critters.py", combined_a4))
    return promoted


def _promote_pack_b() -> list[Path]:
    promoted: list[Path] = []

    # B1: CB_02 EmberCore Automaton
    promoted.append(
        _copy_raw(
            "fb_s2_b1_cyberbrick_fasttrack/build_cb02_embercore_automaton.py",
            "models/hero_props/build_cb02_embercore_automaton.py",
        )
    )

    # B2: P2S & H2S Purge Chute + Hotend/Plate Dock
    promoted.append(
        _copy_raw(
            "fb_s2_b2_p2s_h2s_chute_and_dock/build_p2s_h2s_chute_dock_suite.py",
            "models/mechanisms/build_p2s_h2s_chute_dock.py",
        )
    )

    # B3: GrimDad ObjectiveForge No-AMS (make self-contained using promoted cosplaydad.cad.grimdad_maker_mark!)
    b3_txt = (LABS / "fb_s2_b3_objectiveforge_no_ams/build_objectiveforge_no_ams.py").read_text(encoding="utf-8")
    b3_txt = b3_txt.replace(
        "LAB_DIR = Path(__file__).resolve().parent\nif str(LAB_DIR) not in sys.path:\n    sys.path.insert(0, str(LAB_DIR))\n",
        "",
    )
    b3_adapter = '''
class _GrimDadMarkBridge:
    """Thin adapter bridging ObjectiveForge deboss calls onto canonical `cosplaydad.cad.maker_mark`."""

    @staticmethod
    def apply_grimdad_underside_deboss(
        manifold: mf.Manifold,
        *,
        width_mm: float = 24.0,
        depth_mm: float = 0.44,
        center_xy: Tuple[float, float] = (0.0, 0.0),
        rot_deg: float = 0.0,
        nozzle_mm: float = 0.4,
    ) -> Tuple[mf.Manifold, Dict[str, Any]]:
        from cosplaydad.cad.grimdad_maker_mark import stamp_grimdad_underside_manifold

        return stamp_grimdad_underside_manifold(
            manifold,
            kind="grimdad",
            width_mm=float(width_mm),
            nozzle_mm=float(nozzle_mm),
            max_depth_mm=float(depth_mm),
            center_xy=(float(center_xy[0]), float(center_xy[1])),
            yaw_deg=float(rot_deg),
        )


gmark = _GrimDadMarkBridge()
'''
    b3_txt = b3_txt.replace("import grimdad_mark as gmark", b3_adapter.strip())
    promoted.append(_write_text("models/terrain/build_grimdad_objectiveforge_no_ams.py", b3_txt))

    # B4: GrimDad Geared Mini Paint Handle (swap _A1_DIR import -> canonical cosplaydad modules!)
    b4_txt = (LABS / "fb_s2_b4_geared_mini_paint_handle/build_grimdad_paint_handle.py").read_text(encoding="utf-8")
    b4_old_block = '''# Optional read-only import of Sibling Sprint A1 canonical GrimDad mark & IP firewall
# (wave-B graduation moves these into cosplaydad.cad.maker_mark & cosplaydad.publishing.ip_and_seo)
_A1_DIR = Path(__file__).resolve().parent.parent / "fb_s2_a1_grimdad_mark_and_ip_firewall"
if _A1_DIR.is_dir() and str(_A1_DIR) not in sys.path:
    sys.path.insert(0, str(_A1_DIR))

try:
    import grimdad_maker_mark as gmm  # type: ignore
except Exception:  # pragma: no cover
    gmm = None

try:
    import grimdad_ip_firewall as gip  # type: ignore
except Exception:  # pragma: no cover
    gip = None'''
    b4_new_block = '''from cosplaydad.cad import grimdad_maker_mark as gmm
from cosplaydad.publishing import grimdad_ip_firewall as gip'''
    assert b4_old_block in b4_txt, "Expected _A1_DIR block in build_grimdad_paint_handle.py"
    b4_txt = b4_txt.replace(b4_old_block, b4_new_block)
    promoted.append(_write_text("models/terrain/build_grimdad_paint_handle.py", b4_txt))

    # B5: DragonForge Wall Hardware
    promoted.append(
        _copy_raw(
            "fb_s2_b5_dragonforge_wall_hardware/build_dragonforge_wall_hardware.py",
            "models/hero_props/build_dragonforge_wall_hardware.py",
        )
    )
    return promoted


def _promote_pack_c() -> list[Path]:
    promoted: list[Path] = []

    # C1: Media Cover AutoLab -> cosplaydad/media/cover_autolab.py
    c1_txt = (LABS / "fb_s2_c1_media_cover_autolab/media_cover_autolab.py").read_text(encoding="utf-8")
    c1_txt = c1_txt.replace('prog="cd3d autolab media-cover"', 'prog="cd3d cover-autolab"')
    # Add `main` alias for _delegate_module("cosplaydad.media.cover_autolab", ...)
    c1_txt = c1_txt.replace(
        'if __name__ == "__main__":\n    raise SystemExit(media_cover_cli())',
        'main = media_cover_cli\n\n\nif __name__ == "__main__":\n    raise SystemExit(media_cover_cli())',
    )
    promoted.append(_write_text("cosplaydad/media/cover_autolab.py", c1_txt))

    # C2: EmberStage 5-Angle Capture Gate + Console Panel + HTML UI
    promoted.append(
        _copy_raw(
            "fb_s2_c2_emberstage_5angle_gate/emberstage_capture_gate.py",
            "cosplaydad/media/emberstage_capture_gate.py",
        )
    )
    promoted.append(
        _copy_raw(
            "fb_s2_c2_emberstage_5angle_gate/emberstage_console_panel.py",
            "cosplaydad/media/emberstage_console_panel.py",
        )
    )
    promoted.append(
        _copy_raw(
            "fb_s2_c2_emberstage_5angle_gate/emberstage_console_ui.html",
            "cosplaydad/media/emberstage_console_ui.html",
        )
    )

    # C3: Studio Policy Engine -> cosplaydad/policy/
    promoted.append(
        _copy_raw(
            "fb_s2_c3_studio_policy_and_calibration/studio_policy.yaml",
            "cosplaydad/policy/studio_policy.yaml",
        )
    )
    sp_txt = (LABS / "fb_s2_c3_studio_policy_and_calibration/studio_policy.py").read_text(encoding="utf-8")
    sp_cli_old = '''def _cli() -> int:
    ap = argparse.ArgumentParser(description="@CosplayDad3D Studio Policy Loader & Drift Auditor")
    ap.add_argument("--policy", default=str(DEFAULT_POLICY_PATH))
    ap.add_argument("--audit-drift", action="store_true")
    ap.add_argument("--markdown", action="store_true")
    ap.add_argument("--repo-root", default=None)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    pol = load_policy(args.policy)
    if args.audit_drift:
        rep = audit_repo_policy_drift(args.repo_root, pol)
        if args.markdown:
            print(rep.to_markdown())
        else:
            print(json.dumps(rep.to_dict(), indent=2))
        return 0
    if args.json:
        print(dump_policy_json(pol))
    else:
        print(dump_policy_yaml(pol))
    return 0


if __name__ == "__main__":
    raise SystemExit(_cli())'''
    sp_cli_new = '''def _cli(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(
        prog="cd3d policy-check",
        description="@CosplayDad3D Studio Policy Loader & Drift Auditor",
    )
    ap.add_argument("--policy", default=str(DEFAULT_POLICY_PATH))
    ap.add_argument("--audit-drift", action="store_true", help="Run AST + semantic read-only repo drift audit")
    ap.add_argument("--markdown", action="store_true", help="Render drift audit as Markdown")
    ap.add_argument("--repo-root", default=None, help="Optional repository root override")
    ap.add_argument("--json", action="store_true", help="Emit canonical studio policy as JSON")
    ap.add_argument("--strict", action="store_true", help="Exit non-zero if error-level drift findings exist")
    args = ap.parse_args(list(argv) if argv is not None else None)

    pol = load_policy(args.policy)
    if args.audit_drift:
        rep = audit_repo_policy_drift(args.repo_root, pol)
        if args.markdown:
            print(rep.to_markdown())
        else:
            print(json.dumps(rep.to_dict(), indent=2))
        if args.strict and any(f.severity == "error" for f in rep.findings):
            return 1
        return 0
    if args.json:
        print(dump_policy_json(pol))
    else:
        print(dump_policy_yaml(pol))
    return 0


main = _cli


if __name__ == "__main__":
    raise SystemExit(_cli())'''
    assert sp_cli_old in sp_txt, "Expected _cli block in studio_policy.py"
    sp_txt = sp_txt.replace(sp_cli_old, sp_cli_new)
    promoted.append(_write_text("cosplaydad/policy/studio_policy.py", sp_txt))

    policy_init = '''"""
`@CosplayDad3D` Single Machine-Readable Studio Policy Engine (`cosplaydad.policy`)
==================================================================================
Encodes every locked Kevin standing ruling (`studio_policy.yaml`) plus typed
runtime validators and AST/semantic read-only repository drift auditing.
"""

from __future__ import annotations

from cosplaydad.policy.studio_policy import (
    DEFAULT_POLICY_PATH,
    PolicyDriftFinding,
    PolicyDriftReport,
    PolicyValidationError,
    StudioPolicy,
    audit_repo_policy_drift,
    check_firewall_text,
    dump_policy_json,
    dump_policy_yaml,
    get_studio_policy,
    is_velvetcaliper_code,
    load_policy,
    validate_boost,
    validate_maker_mark,
    validate_policy_dict,
    validate_preset,
    validate_tags,
    validate_title,
)

__all__ = [
    "DEFAULT_POLICY_PATH",
    "PolicyDriftFinding",
    "PolicyDriftReport",
    "PolicyValidationError",
    "StudioPolicy",
    "audit_repo_policy_drift",
    "check_firewall_text",
    "dump_policy_json",
    "dump_policy_yaml",
    "get_studio_policy",
    "is_velvetcaliper_code",
    "load_policy",
    "validate_boost",
    "validate_maker_mark",
    "validate_policy_dict",
    "validate_preset",
    "validate_tags",
    "validate_title",
]
'''
    promoted.append(_write_text("cosplaydad/policy/__init__.py", policy_init))

    # C3: Print-Back Calibration Engine -> cosplaydad/ops/printback_calibration.py
    promoted.append(
        _copy_raw(
            "fb_s2_c3_studio_policy_and_calibration/printback_calibration.py",
            "cosplaydad/ops/printback_calibration.py",
        )
    )

    # C4: Crosspost Packager -> cosplaydad/publishing/crosspost_packager.py (web leadgen stays staged!)
    cp_txt = (LABS / "fb_s2_c4_crosspost_and_web_leadgen/crosspost_packager.py").read_text(encoding="utf-8")
    cp_cli_old = '''def _cli() -> int:
    ap = argparse.ArgumentParser(description="Compile Printables & Thangs cross-post bundles (Drive read-only).")
    ap.add_argument("--model-dir", required=True, help="Path to verified MakerWorld model folder on Drive")
    ap.add_argument("--out-root", required=True, help="Staging output root directory")
    ap.add_argument("--drive-root", default=None, help="Optional Google Drive !cosplaydad3d root for catalog lookup")
    ap.add_argument("--no-photos", action="store_true", help="Skip photo copy/normalization")
    args = ap.parse_args()

    res = package_model_for_crosspost(
        Path(args.model_dir),
        Path(args.out_root),
        drive_root=Path(args.drive_root) if args.drive_root else None,
        copy_photos=not args.no_photos,
    )
    print(json.dumps(res.to_dict(), indent=2))
    return 0 if not res.leaks_found else 2


if __name__ == "__main__":
    raise SystemExit(_cli())'''
    cp_cli_new = '''def _cli(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(
        prog="cd3d crosspost",
        description="Compile Printables & Thangs cross-post bundles (Drive read-only, Exclusive=OFF).",
    )
    ap.add_argument("--model-dir", default=None, help="Path to verified MakerWorld model folder on Drive")
    ap.add_argument("--out-root", default=None, help="Staging output root directory")
    ap.add_argument("--drive-root", default=None, help="Optional Google Drive !cosplaydad3d root for catalog lookup")
    ap.add_argument("--no-photos", action="store_true", help="Skip photo copy/normalization")
    ap.add_argument("--audit-catalog", action="store_true", help="Run read-only catalog-wide cross-post eligibility audit")
    args = ap.parse_args(list(argv) if argv is not None else None)

    if args.audit_catalog:
        from cosplaydad.config import find_drive_root

        dr = Path(args.drive_root) if args.drive_root else find_drive_root()
        print(json.dumps(audit_catalog_crosspost_eligibility(dr), indent=2))
        return 0

    if not args.model_dir or not args.out_root:
        ap.error("--model-dir and --out-root are required unless --audit-catalog is specified.")

    res = package_model_for_crosspost(
        Path(args.model_dir),
        Path(args.out_root),
        drive_root=Path(args.drive_root) if args.drive_root else None,
        copy_photos=not args.no_photos,
    )
    print(json.dumps(res.to_dict(), indent=2))
    return 0 if not res.leaks_found else 2


main = _cli


if __name__ == "__main__":
    raise SystemExit(_cli())'''
    assert cp_cli_old in cp_txt, "Expected _cli block in crosspost_packager.py"
    cp_txt = cp_txt.replace(cp_cli_old, cp_cli_new)
    promoted.append(_write_text("cosplaydad/publishing/crosspost_packager.py", cp_txt))
    return promoted


def _promote_pack_d() -> list[Path]:
    promoted: list[Path] = []

    # D1, D2, D4 -> cosplaydad/labs/autolab/
    promoted.append(
        _copy_raw(
            "fb_s2_d1_autolab_domain_mechanism/autolab_mechanism_domain.py",
            "cosplaydad/labs/autolab/autolab_mechanism_domain.py",
        )
    )
    promoted.append(
        _copy_raw(
            "fb_s2_d2_autolab_wearable_armor_suite/autolab_wearable_armor_suite.py",
            "cosplaydad/labs/autolab/autolab_wearable_armor_suite.py",
        )
    )
    promoted.append(
        _copy_raw(
            "fb_s2_d4_autolab_3axis_cv_diff/multiview_3axis_cv_diff.py",
            "cosplaydad/labs/autolab/multiview_3axis_cv_diff.py",
        )
    )
    promoted.append(
        _copy_raw(
            "fb_s2_d4_autolab_3axis_cv_diff/autolab_v10_autopilot.py",
            "cosplaydad/labs/autolab/autolab_v10_autopilot.py",
        )
    )

    # D3: Community Strap Buckles -> generators/cosplay_buckles/ WITH SL_38mm_Female 1-line fix!
    promoted.append(
        _copy_raw(
            "fb_s2_d3_community_strap_buckles/cosplay_armor_buckles_customizer.scad",
            "generators/cosplay_buckles/cosplay_armor_buckles_customizer.scad",
        )
    )
    promoted.append(
        _copy_raw(
            "fb_s2_d3_community_strap_buckles/physics_verifier.py",
            "generators/cosplay_buckles/physics_verifier.py",
        )
    )
    promoted.append(
        _copy_raw(
            "fb_s2_d3_community_strap_buckles/MODEL_LISTING.md",
            "generators/cosplay_buckles/MODEL_LISTING.md",
        )
    )

    d3_txt = (LABS / "fb_s2_d3_community_strap_buckles/build_buckles_ready_plates.py").read_text(encoding="utf-8")
    # Apply Option A documented fix on SL_38mm_Female: stamp upward-facing onto flat open inner
    # pocket floor Z = SL_H_FLOOR = 1.45 mm, depth = 0.45 mm (leaves 1.00 mm solid baseplate below,
    # 100% open sky above -> ZERO floating vertical shells, 10/10 Bambu CLI plates clean!).
    old_stamp_fn = '''def _stamp_flat_buckle_back(
    m: mf.Manifold,
    shield_width_mm: float,
    stamp_center_x_mm: float,
    stamp_center_y_mm: float = 0.0,
    face: str = "top",
) -> Tuple[mf.Manifold, int, int]:
    """Boolean-subtract the full `COSPLAY / DAD 3D` shield onto the flat buckle back (`top` or `bottom`)."""
    bb = m.bounding_box()
    if abs(float(bb[2])) > 1e-4:
        m = m.translate([0.0, 0.0, -float(bb[2])])
        bb = m.bounding_box()
    z_top = float(bb[5])
    if face == "top":
        probe_z = z_top - 0.15
        holes_before = count_underside_mark_holes(m, z_probe=probe_z)
        cutter = _cached_shield_cutter(float(shield_width_mm), face="top", max_depth_mm=0.50)
        stamped = m - cutter.translate([float(stamp_center_x_mm), float(stamp_center_y_mm), z_top])
    else:
        probe_z = 0.15
        holes_before = count_underside_mark_holes(m, z_probe=probe_z)
        cutter = _cached_shield_cutter(float(shield_width_mm), face="bottom", max_depth_mm=0.34)
        stamped = m - cutter.translate([float(stamp_center_x_mm), float(stamp_center_y_mm), 0.0])'''

    new_stamp_fn = '''def _stamp_flat_buckle_back(
    m: mf.Manifold,
    shield_width_mm: float,
    stamp_center_x_mm: float,
    stamp_center_y_mm: float = 0.0,
    face: str = "top",
) -> Tuple[mf.Manifold, int, int]:
    """Boolean-subtract the full `COSPLAY / DAD 3D` shield onto the flat buckle surface (`top`, `pocket_floor`, or `bottom`)."""
    bb = m.bounding_box()
    if abs(float(bb[2])) > 1e-4:
        m = m.translate([0.0, 0.0, -float(bb[2])])
        bb = m.bounding_box()
    z_top = float(bb[5])
    if face == "top":
        probe_z = z_top - 0.15
        holes_before = count_underside_mark_holes(m, z_probe=probe_z)
        cutter = _cached_shield_cutter(float(shield_width_mm), face="top", max_depth_mm=0.50)
        stamped = m - cutter.translate([float(stamp_center_x_mm), float(stamp_center_y_mm), z_top])
    elif face == "pocket_floor":
        # Open-sky inner pocket floor on Slide-Lock Female (SL_H_FLOOR = 1.45 mm, depth = 0.45 mm -> 1.00 mm solid baseplate, 0 floating shells!)
        z_floor = 1.45
        probe_z = z_floor - 0.15
        holes_before = count_underside_mark_holes(m, z_probe=probe_z)
        cutter = _cached_shield_cutter(float(shield_width_mm), face="top", max_depth_mm=0.45)
        stamped = m - cutter.translate([float(stamp_center_x_mm), float(stamp_center_y_mm), z_floor])
    else:
        probe_z = 0.15
        holes_before = count_underside_mark_holes(m, z_probe=probe_z)
        cutter = _cached_shield_cutter(float(shield_width_mm), face="bottom", max_depth_mm=0.34)
        stamped = m - cutter.translate([float(stamp_center_x_mm), float(stamp_center_y_mm), 0.0])'''

    assert old_stamp_fn in d3_txt, "Expected _stamp_flat_buckle_back in build_buckles_ready_plates.py"
    d3_txt = d3_txt.replace(old_stamp_fn, new_stamp_fn)
    old_sl_line = '}, shield_width_mm=20.5, stamp_cx_mm=_compute_sl_female_stamp_x(38.0, 2.6), stamp_face="bottom"),'
    new_sl_line = '}, shield_width_mm=20.5, stamp_cx_mm=_compute_sl_female_stamp_x(38.0, 2.6), stamp_face="pocket_floor"),'
    assert old_sl_line in d3_txt, "Expected SL_38mm_Female recipe line in build_buckles_ready_plates.py"
    d3_txt = d3_txt.replace(old_sl_line, new_sl_line)
    promoted.append(_write_text("generators/cosplay_buckles/build_buckles_ready_plates.py", d3_txt))
    return promoted


def _promote_pack_e() -> list[Path]:
    promoted: list[Path] = []

    # E2: Zero-OOM config guard + Batch 3MF preset repair + Pre-publish remediation stager + Unified backlog_repair facade
    promoted.append(
        _copy_raw(
            "fb_s2_e2_backlog_3mf_repair_and_remed/zero_oom_config_guard.py",
            "cosplaydad/publishing/zero_oom_config.py",
        )
    )

    b3r_txt = (LABS / "fb_s2_e2_backlog_3mf_repair_and_remed/batch_3mf_preset_repair.py").read_text(encoding="utf-8")
    b3r_txt = re.sub(
        r"# Support both package-relative.*?import zero_oom_config_guard as zocg\s*(?:# noqa: E402)?",
        "from cosplaydad.publishing import zero_oom_config as zocg",
        b3r_txt,
        flags=re.S,
    )
    assert "import zero_oom_config_guard" not in b3r_txt
    promoted.append(_write_text("cosplaydad/publishing/batch_3mf_repair.py", b3r_txt))

    rem_txt = (LABS / "fb_s2_e2_backlog_3mf_repair_and_remed/prepublish_remediation_stager.py").read_text(encoding="utf-8")
    rem_txt = re.sub(
        r"_THIS_DIR = Path\(__file__\)\.resolve\(\)\.parent.*?import zero_oom_config_guard as zocg\s*(?:# noqa: E402)?",
        "from cosplaydad.publishing import batch_3mf_repair as b3r\nfrom cosplaydad.publishing import zero_oom_config as zocg",
        rem_txt,
        flags=re.S,
    )
    assert "import batch_3mf_preset_repair" not in rem_txt
    promoted.append(_write_text("cosplaydad/publishing/remediation_stager.py", rem_txt))

    facade = '''#!/usr/bin/env python3
"""
Unified Backlog `.3mf` Zero-OOM Preset Repair & Pre-Publish Remediation (`cosplaydad.publishing.backlog_repair`)
=================================================================================================================
Promoted from ForgeBlitz Stage 2 Pack E2 (`fb_s2_e2_backlog_3mf_repair_and_remed`, S=100.0).
Provides a single discoverable production API & CLI (`cd3d backlog-repair`) for:
  - `scan`       : Read-only Drive scan for rejected-preset & un-audited backlog `.3mf`s
  - `repair-3mf` : Zero-OOM Standard-Preset P2S + A1 Mini `.3mf` re-packer & audit factory
  - `remediate`  : Non-destructive pre-publish staged Zero-FAIL remediation bundles + dashboard
  - `check-oom`  : Fail-closed Bambu Studio Zero-OOM `project_settings.config` array-length guard

SAFETY: Google Drive (`!cosplaydad3d`) is 100% READ-ONLY during scan/repair/remediate;
all outputs stage locally with dry-run-by-default apply scripts.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Optional, Sequence

from cosplaydad.publishing.batch_3mf_repair import (
    DEFAULT_STAGING_ROOT,
    PRIORITY_REJECTED_CODES,
    PRIORITY_UNAUDITED_IN_PROD_CODES,
    repair_single_model_3mf,
    run_batch_3mf_repair,
    scan_backlog_3mfs,
    write_safe_apply_script,
)
from cosplaydad.publishing.remediation_stager import (
    PREPUBLISH_TARGET_CODES,
    remediate_single_model,
    run_prepublish_remediation,
    write_remediation_dashboard,
    write_safe_remediation_apply_script,
)
from cosplaydad.publishing.zero_oom_config import (
    STANDARD_A1M_PRESET,
    STANDARD_P2S_PRESET,
    audit_zero_oom_config,
    build_zero_oom_project_settings,
)


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(
        prog="cd3d backlog-repair",
        description="Zero-OOM Standard-Preset .3mf Repair & Pre-Publish Remediation Engine (Drive read-only)",
    )
    sub = ap.add_subparsers(dest="subcmd", required=True)

    p_scan = sub.add_parser("scan", help="Scan Drive read-only for rejected-preset & backlog .3mf archives")
    p_scan.add_argument("--drive-root", type=Path, default=None)

    p_rep = sub.add_parser("repair-3mf", help="Stage Zero-OOM Standard-Preset P2S + A1 Mini repaired .3mf packs")
    p_rep.add_argument("--staging-dir", type=Path, default=DEFAULT_STAGING_ROOT)
    p_rep.add_argument("--models", nargs="*", help="Specific MW codes to repair")
    p_rep.add_argument("--include-unaudited", nargs="*", default=[])
    p_rep.add_argument("--max-models", type=int, default=None)
    p_rep.add_argument("--no-render", action="store_true")
    p_rep.add_argument("--no-slicer", action="store_true")
    p_rep.add_argument("--no-a1m", action="store_true")

    p_rem = sub.add_parser("remediate", help="Stage non-destructive Zero-FAIL pre-publish remediation bundles")
    p_rem.add_argument("--staging-dir", type=Path, default=DEFAULT_STAGING_ROOT)
    p_rem.add_argument("--models", nargs="*", default=list(PREPUBLISH_TARGET_CODES))
    p_rem.add_argument("--verify-slicer", action="store_true")

    p_oom = sub.add_parser("check-oom", help="Run fail-closed Zero-OOM Bambu config guard on a .3mf file")
    p_oom.add_argument("tmf_path", type=Path)

    args = ap.parse_args(list(argv) if argv is not None else None)
    if args.subcmd == "scan":
        scan = scan_backlog_3mfs(drive_root=args.drive_root)
        print(json.dumps({k: v for k, v in scan.items() if k != "unaudited_in_production"}, indent=2))
        return 0
    if args.subcmd == "repair-3mf":
        res = run_batch_3mf_repair(
            staging_root=args.staging_dir,
            target_codes=args.models,
            include_unaudited=args.include_unaudited,
            max_models=args.max_models,
            render_3d=not args.no_render,
            verify_slicer=not args.no_slicer,
            generate_a1m=not args.no_a1m,
        )
        print(json.dumps(res["metrics"], indent=2))
        return 0
    if args.subcmd == "remediate":
        res = run_prepublish_remediation(
            staging_root=args.staging_dir,
            codes=args.models,
            verify_slicer=bool(args.verify_slicer),
        )
        print(json.dumps(res["metrics"], indent=2))
        return 0
    rep = audit_zero_oom_config(args.tmf_path)
    print(json.dumps(rep, indent=2))
    return 0 if rep.get("passed") else 1


__all__ = [
    "DEFAULT_STAGING_ROOT",
    "PREPUBLISH_TARGET_CODES",
    "PRIORITY_REJECTED_CODES",
    "PRIORITY_UNAUDITED_IN_PROD_CODES",
    "STANDARD_A1M_PRESET",
    "STANDARD_P2S_PRESET",
    "audit_zero_oom_config",
    "build_zero_oom_project_settings",
    "main",
    "remediate_single_model",
    "repair_single_model_3mf",
    "run_batch_3mf_repair",
    "run_prepublish_remediation",
    "scan_backlog_3mfs",
    "write_remediation_dashboard",
    "write_safe_apply_script",
    "write_safe_remediation_apply_script",
]


if __name__ == "__main__":
    raise SystemExit(main())
'''
    promoted.append(_write_text("cosplaydad/publishing/backlog_repair.py", facade))
    return promoted


def main() -> int:
    all_promoted: list[Path] = []
    all_promoted.extend(_promote_pack_a())
    all_promoted.extend(_promote_pack_b())
    all_promoted.extend(_promote_pack_c())
    all_promoted.extend(_promote_pack_d())
    all_promoted.extend(_promote_pack_e())

    py_count = 0
    for p in all_promoted:
        assert p.is_file(), f"Missing promoted file: {p}"
        if p.suffix == ".py":
            src = p.read_text(encoding="utf-8")
            ast.parse(src, filename=str(p))
            assert "labs.active" not in src, f"Leaked labs.active import in {p}"
            py_count += 1
    print(f"Promoted {len(all_promoted)} files ({py_count} Python files AST-verified, 0 labs.active imports):")
    for p in all_promoted:
        print("  OK", p.relative_to(WS).as_posix())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
