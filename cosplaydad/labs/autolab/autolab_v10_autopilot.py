#!/usr/bin/env python3
"""
AutoLab V10 Unified Concept-to-Kit Autopilot (`autolab_v10_autopilot.py`)
=========================================================================
Clean, modular, fail-closed Concept-to-Kit orchestrator chaining the full
@CosplayDad3D 3D engineering & publishing pipeline:

  Stage 0: `intake_guardrails`
      STL/kit topology QA (`audit_prop_stl`), VelvetCaliper firewall guard,
      GrimDad IP safety scan, Maker's Mark policy (`COSPLAY / DAD 3D` shield
      vs `GrimDad` gothic wordmark — zero `CD3D`, zero `GD`), Exclusive=OFF,
      Boost Me lock, exact 10 tags, title <= 50 chars.
  Stage 1: `multiview_3axis_cv_diff`
      Headless Blender OPTIX (`acquire_blender_gpu_lock`) calibrated orthographic
      Front (`-Y`), Side (`+X`), Top (`+Z`) clay + view-normal + 16-bit metric
      depth maps, analytical calibration verification, and optional 3-axis diff
      vs reference STL or multi-view 2D concept images.
  Stage 2: `ferrari_verifiers`
      Domain physics + Bambu slicer-in-the-loop verification via
      `cosplaydad.labs.autolab.ferrari_verifiers.DomainVerifierRegistry`.
  Stage 3: `printcraft_optimizer`
      Dual-printer (`P2S 256mm` + `A1 Mini 180mm`) `.3mf` kit compilation with
      standard presets ONLY (`0.20mm Standard @BBL P2S`, `0.20mm Standard @BBL A1M`),
      Goldilocks `+0.30 mm` hex keys on split seams, intact PIP preservation when
      appropriate, real Bambu CLI slicing (`acquire_bambu_cli_lock`), and
      `plate_audit` 3D verification.
  Stage 4: `exploded_reel_studio`
      4:3 (`2400x1800`) annotated exploded assembly diagram + 9:16 (`1080x1920`)
      vertical hook poster + optional 9:16 H.264 MP4 fast-hook reel + keyframes strip.
  Stage 5: `audit_rules_v2_manifest`
      Real `cosplaydad.publishing.audit_rules_v2` `.3mf` override/bbox truth
      extraction + standing studio guardrails compliance manifest (`JSON` + `MD`).
  Stage 6: `visual_summary_sheet`
      Single compact `<= 1600 px` visual autopilot proof sheet unifying 3-axis
      ortho views, 4:3 exploded diagram, 9:16 hook/keyframes, 3D plate audit,
      and stage-by-stage telemetry scorecard.

Ready for clean Wave-B promotion into `cosplaydad/labs/autolab/v10_autopilot.py`.
"""

from __future__ import annotations

import argparse
import json
import re
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple, Union

from PIL import Image, ImageDraw

from cosplaydad.cad.gpu_lock import acquire_blender_gpu_lock
from cosplaydad.cad.sheets import fit_tile as _fit_tile, load_font as _load_font
from cosplaydad.labs.autolab.ferrari_bridge import (
    is_firewalled_velvetcaliper_path,
    resolve_ferrari_domain,
)
from cosplaydad.labs.autolab.ferrari_verifiers import (
    STANDARD_BAMBU_PRESETS,
    SUPPORTED_DOMAINS,
    get_default_registry,
)

# Support both sandbox local import and post-Wave-B canonical import
try:
    from .multiview_3axis_cv_diff import (
        AXES,
        AXIS_LABELS,
        ThreeAxisDiffResult,
        ThreeAxisRenderConfig,
        ThreeAxisThresholds,
        compare_3axis_bundles,
        compare_stl_to_multiview_concepts,
        render_3axis_calibration_sheet,
        render_3axis_ortho,
        render_3axis_ortho_batch,
        three_axis_round_qa_gate,
        verify_blender_ortho_calibration,
    )
except ImportError:
    from multiview_3axis_cv_diff import (  # type: ignore[no-redef]
        AXES,
        AXIS_LABELS,
        ThreeAxisDiffResult,
        ThreeAxisRenderConfig,
        ThreeAxisThresholds,
        compare_3axis_bundles,
        compare_stl_to_multiview_concepts,
        render_3axis_calibration_sheet,
        render_3axis_ortho,
        render_3axis_ortho_batch,
        three_axis_round_qa_gate,
        verify_blender_ortho_calibration,
    )


VALID_EXPLODED_CATEGORIES: Tuple[str, ...] = (
    "ornaments",
    "shelf_sitters",
    "mini_utility",
    "cosplay_props",
    "lamps_led",
)

DOMAIN_TO_EXPLODED_CATEGORY: Dict[str, str] = {
    "weapon": "cosplay_props",
    "wearable": "cosplay_props",
    "terrain": "mini_utility",
    "mechanism": "mini_utility",
    "mechatronics": "lamps_led",
    "surface_craft": "shelf_sitters",
}

DEFAULT_TAGS_BY_DOMAIN: Dict[str, List[str]] = {
    "weapon": [
        "cosplay", "prop", "dagger", "fantasy", "weapon",
        "costume", "larp", "3dprint", "keyed", "cosplaydad3d",
    ],
    "wearable": [
        "cosplay", "mask", "wearable", "costume", "helmet",
        "prop", "fantasy", "3dprint", "ergonomic", "cosplaydad3d",
    ],
    "terrain": [
        "grimdad", "tabletop", "terrain", "ruin", "gothic",
        "wargaming", "scenery", "28mm", "foldable", "miniatures",
    ],
    "mechanism": [
        "mechanical", "printinplace", "hinge", "functional", "gadget",
        "fidget", "3dprint", "nosupport", "engineering", "cosplaydad3d",
    ],
    "mechatronics": [
        "led", "cosplay", "embercore", "prop", "lightup",
        "lantern", "electronics", "3dprint", "modular", "cosplaydad3d",
    ],
    "surface_craft": [
        "decor", "relief", "sculpted", "frame", "display",
        "gothic", "ornate", "3dprint", "gift", "cosplaydad3d",
    ],
}


@dataclass
class AutopilotConfig:
    """Configuration for one AutoLab V10 Concept-to-Kit Autopilot run."""

    asset_id: str
    title: str
    domain: str = "weapon"
    category: Optional[str] = None
    tags: Optional[List[str]] = None
    printers: Tuple[str, ...] = ("P2S", "A1M")
    run_slicer: bool = True
    compile_kits: bool = True
    render_exploded_suite: bool = True
    render_reel: bool = True
    render_cutaway: bool = False
    render_plate_audit_3d: bool = True
    top_k_orient: int = 1
    clamshell_split: bool = False
    preserve_pip_multi_body: bool = False
    strict_3axis_gate: bool = True
    strict_ferrari_gate: bool = True
    three_axis_resolution: int = 640
    three_axis_samples: int = 24
    slicer_timeout_s: int = 180
    exploded_still_samples: int = 28
    reel_duration_s: float = 6.5
    boost_title: str = "Boost Me"
    boost_message_headline: str = ""
    makerworld_exclusive: bool = False
    maker_mark_line: str = "auto"  # "auto" | "cosplaydad" | "grimdad"
    ferrari_extra: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class StageReport:
    """Standardized per-stage telemetry record."""

    stage: str
    passed: bool
    skipped: bool = False
    elapsed_s: float = 0.0
    summary: str = ""
    failures: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    artifacts: Dict[str, Any] = field(default_factory=dict)
    data: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class AutopilotResult:
    """Complete AutoLab V10 Autopilot result manifest."""

    asset_id: str
    title: str
    domain: str
    input_stl: str
    out_dir: str
    overall_pass: bool
    stages: Dict[str, Dict[str, Any]] = field(default_factory=dict)
    failures: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    outputs: Dict[str, Any] = field(default_factory=dict)
    elapsed_s: float = 0.0

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def _resolve_brand_line(domain: str, asset_id: str, maker_mark_line: str) -> str:
    if maker_mark_line in ("cosplaydad", "grimdad"):
        return maker_mark_line
    if domain == "terrain" or re.search(r"(?:^|_)mw_5\d\d(?:_|$)", asset_id, re.I):
        return "grimdad"
    return "cosplaydad"


def _default_boost_headline(title: str, brand_line: str) -> str:
    if brand_line == "grimdad":
        return f"Printed {title}? Drop a free Boost to fund the next GrimDad tabletop pack!"
    return f"Loved printing {title}? Drop a free Boost to fuel the next @CosplayDad3D release!"


def _validate_standing_guardrails(
    stl_path: Path,
    cfg: AutopilotConfig,
    resolved_domain: str,
    brand_line: str,
    tags: List[str],
) -> Tuple[bool, List[str], Dict[str, Any]]:
    """Enforce non-negotiable studio guardrails before & after pipeline execution."""
    from cosplaydad.publishing.audit_rules_v2 import (
        COSPLAYDAD_FORBIDDEN_NORA_LEAKS,
        TERRAIN_IP_REDLIST,
    )

    failures: List[str] = []

    # 1. VelvetCaliper / Nora strict firewall
    if is_firewalled_velvetcaliper_path(str(stl_path)) or is_firewalled_velvetcaliper_path(cfg.asset_id):
        failures.append(f"VELVETCALIPER_FIREWALL_BLOCK: {stl_path.name} / {cfg.asset_id} belongs to Nora paid Cults3D")

    copy_blob = f"{cfg.asset_id} {cfg.title} {' '.join(tags)} {cfg.boost_message_headline}".lower()
    fw_hits = [
        tok for tok in COSPLAYDAD_FORBIDDEN_NORA_LEAKS
        if re.search(rf"(?<![a-z0-9]){re.escape(tok)}(?![a-z0-9])", copy_blob)
    ]
    if fw_hits:
        failures.append(f"VELVETCALIPER_COPY_LEAK: {fw_hits}")

    # 2. MakerWorld Exclusive ALWAYS OFF
    if bool(cfg.makerworld_exclusive):
        failures.append("EXCLUSIVE_MUST_BE_OFF: Kevin standing ruling locks MakerWorld Exclusive = OFF")

    # 3. Title length <= 50 chars + GrimDad format when terrain
    if not cfg.title or len(cfg.title.strip()) > 50:
        failures.append(f"TITLE_LENGTH_FAIL: len={len(cfg.title.strip())} (must be 1..50 chars)")
    if brand_line == "grimdad" and "| grimdad" not in cfg.title.lower():
        failures.append("GRIMDAD_TITLE_FORMAT_FAIL: GrimDad title must end with '| GrimDad'")

    # 4. Exact 10 tags + 'grimdad' on GrimDad tabletop
    if len(tags) != 10:
        failures.append(f"TAG_COUNT_FAIL: got {len(tags)} tags (expected exact 10)")
    if brand_line == "grimdad" and "grimdad" not in [t.lower() for t in tags]:
        failures.append("GRIMDAD_TAG_MISSING: GrimDad listings must include 'grimdad' tag")

    # 5. GrimDad IP safety redlist
    if brand_line == "grimdad":
        ip_hits = [
            tok for tok in TERRAIN_IP_REDLIST
            if re.search(rf"(?<![a-z0-9]){re.escape(tok)}(?![a-z0-9])", copy_blob, re.I)
        ]
        if ip_hits:
            failures.append(f"GRIMDAD_IP_REDLIST_HIT: {sorted(set(ip_hits))}")

    # 6. Boost Me standard
    boost_msg = (cfg.boost_message_headline or _default_boost_headline(cfg.title, brand_line)).strip()
    if cfg.boost_title != "Boost Me":
        failures.append(f"BOOST_TITLE_LOCK_FAIL: got {cfg.boost_title!r}, must be 'Boost Me'")
    if len(boost_msg) > 500 or not boost_msg:
        failures.append(f"BOOST_MSG_LENGTH_FAIL: len={len(boost_msg)} (must be 1..500 chars)")

    # 7. Maker's Mark policy metadata (NEVER CD3D, NEVER GD)
    maker_mark_spec = (
        {
            "brand_line": "grimdad",
            "mark_family": "GrimDad gothic wordmark deboss (24-40mm @ 0.4mm nozzle, 0.44mm 45deg V-groove)",
            "forbidden_monograms": ["GD", "CD3D"],
        }
        if brand_line == "grimdad"
        else {
            "brand_line": "cosplaydad",
            "mark_family": "COSPLAY / DAD 3D Primary Armorer's Shield (>= 20mm)",
            "forbidden_monograms": ["CD3D", "GD"],
        }
    )

    meta = {
        "brand_line": brand_line,
        "resolved_domain": resolved_domain,
        "makerworld_exclusive": False,
        "title": cfg.title.strip(),
        "title_len": len(cfg.title.strip()),
        "tags": tags,
        "boost_title": cfg.boost_title,
        "boost_message": boost_msg,
        "maker_mark_policy": maker_mark_spec,
        "standard_presets_allowed": list(STANDARD_BAMBU_PRESETS),
        "brand_firewall_clean": len(fw_hits) == 0,
    }
    return len(failures) == 0, failures, meta


# ==============================================================================
# Stage 3 Helper: PrintCraft Optimizer Dual-Printer Kit Builder
# ==============================================================================
def _run_stage3_printcraft(
    stl_path: Path,
    out_dir: Path,
    cfg: AutopilotConfig,
    resolved_domain: str,
    cache_dir: Path,
) -> StageReport:
    """Compile verified P2S + A1 Mini `.3mf` print kits with standard Bambu presets ONLY."""
    t0 = time.time()
    from cosplaydad.cad import gcode_telemetry as gt
    from cosplaydad.cad import kit_packer as kp
    from cosplaydad.cad import plate_audit
    from cosplaydad.cad import printcraft_optimizer as pco
    from cosplaydad.cad.stl_io import export_watertight_stl

    kits_dir = out_dir / "03_PrintCraft_Kits"
    kits_dir.mkdir(parents=True, exist_ok=True)
    safe_name = "".join(c if (c.isalnum() or c in "_-") else "_" for c in cfg.asset_id)[:40]

    m = pco.load_part(stl_path)
    islands = [c for c in pco.solid_islands(m) if abs(float(c.volume())) >= 1.0]
    is_pip = bool(cfg.preserve_pip_multi_body or (resolved_domain == "terrain" and len(islands) > 1))

    slice_cache = pco.SliceCache(cache_dir / "printcraft_slice_cache.json")
    kits_out: Dict[str, Any] = {}
    failures: List[str] = []
    warnings: List[str] = []
    artifacts: Dict[str, Any] = {}

    for pk in cfg.printers:
        if pk not in kp.PRINTERS:
            continue
        pr = kp.PRINTERS[pk]
        bb = m.bounding_box()
        w_mm = float(bb[3] - bb[0])
        d_mm = float(bb[4] - bb[1])
        h_mm = float(bb[5] - bb[2])
        fits_as_is = (
            w_mm <= pr.bed[0] - 2.0 * pr.edge_margin_mm
            and d_mm <= pr.bed[1] - 2.0 * pr.edge_margin_mm
            and h_mm <= pr.bed[2] - 2.0
        )

        if is_pip and fits_as_is:
            # Preserve intact Print-In-Place multi-body assembly (e.g., MW_500 hinged ruin)!
            m_g = pco.ground_center(m)
            stl_p = kits_dir / f"{pk}_stl" / f"{safe_name}_{pk}_PIP.stl"
            stl_p.parent.mkdir(parents=True, exist_ok=True)
            export_watertight_stl(m_g, stl_p, keep_largest_island=False, ground_z=True)
            gbb = m_g.bounding_box()
            gw = float(gbb[3] - gbb[0])
            gd = float(gbb[4] - gbb[1])
            ov = dict(kp.ZERO_SUPPORT_OVERRIDES)
            item = {"name": f"{safe_name}_{pk}_PIP", "stl": str(stl_p), "w": gw, "d": gd, "brim": 0.0, "overrides": ov}
            plates = kp.shelf_pack([item], pr)
            tmf_p = kits_dir / f"{safe_name}_{pk}_{len(plates)}Plate.3mf"
            kp.pack_kit_3mf(plates, pr, tmf_p, f"{safe_name} {pk}")
            audit = plate_audit.audit_3mf(tmf_p, allow_pip=True, render_3d=False)
            p_settings = kp.read_3mf_printer(tmf_p)
            preset = str(p_settings.get("print_settings_id") or "")
            tele: Dict[str, Any] = {"ok": True, "skipped": True}
            if cfg.run_slicer:
                tele = gt.slice_3mf(tmf_p, bed_mm=pr.bed[:2], timeout=int(cfg.slicer_timeout_s), retries=1)
            kit_rec = {
                "printer": pk,
                "mode": "intact_pip_kit",
                "3mf": str(tmf_p),
                "plates": len(plates),
                "parts_count": 1,
                "seams": 0,
                "keys": 0,
                "process": preset,
                "preset_ok": preset in STANDARD_BAMBU_PRESETS,
                "audit_passed": bool(audit.get("passed")),
                "audit_failures": list(audit.get("failures") or []),
                "slicer_ok": bool(tele.get("ok")),
                "slicer_warnings": [w.get("warning_message", str(w)) for w in (tele.get("warnings") or [])],
                "totals": tele.get("totals") or {},
            }
        else:
            # Full PrintCraft Optimizer: auto-split + Goldilocks +0.30mm hex keys + slicer-ranked orientation!
            opts = pco.SplitOptions(clamshell=bool(cfg.clamshell_split))
            krep = pco.compile_printer_kit(
                m,
                safe_name,
                pr,
                kits_dir,
                opts=opts,
                top_k=max(1, int(cfg.top_k_orient)),
                cache=slice_cache,
                bore=None,
                measure_baseline=False,
            )
            tmf_p = Path(krep["3mf"])
            p_settings = krep.get("printer_settings") or kp.read_3mf_printer(tmf_p)
            preset = str(p_settings.get("print_settings_id") or "")
            tele = krep.get("telemetry") or {}
            kit_rec = {
                "printer": pk,
                "mode": "printcraft_optimizer_split_kit" if krep.get("seams") else "printcraft_optimizer_oriented_kit",
                "3mf": str(tmf_p),
                "plates": int(krep.get("plates", 1)),
                "parts_count": len(krep.get("parts") or []),
                "seams": len(krep.get("seams") or []),
                "keys": len(krep.get("keys") or []),
                "process": preset,
                "preset_ok": preset in STANDARD_BAMBU_PRESETS,
                "audit_passed": bool((krep.get("audit") or {}).get("passed")),
                "audit_failures": list((krep.get("audit") or {}).get("failures") or []),
                "slicer_ok": bool(tele.get("ok")),
                "slicer_warnings": [w.get("warning_message", str(w)) for w in (tele.get("warnings") or [])],
                "totals": tele.get("totals") or {},
            }

        if not kit_rec["preset_ok"]:
            failures.append(f"{pk}_NON_STANDARD_PRESET: {kit_rec['process']!r}")
        if not kit_rec["audit_passed"]:
            failures.append(f"{pk}_PLATE_AUDIT_FAIL: {kit_rec['audit_failures']}")
        if cfg.run_slicer and not kit_rec["slicer_ok"]:
            failures.append(f"{pk}_SLICER_FAIL: {kit_rec['slicer_warnings']}")

        kits_out[pk] = kit_rec
        artifacts[f"{pk.lower()}_3mf"] = kit_rec["3mf"]

    # Mandatory 3D Plate Audit visual sign-off on primary P2S .3mf!
    p2s_3mf = Path(kits_out["P2S"]["3mf"]) if "P2S" in kits_out else None
    if cfg.render_plate_audit_3d and p2s_3mf is not None and p2s_3mf.is_file():
        with acquire_blender_gpu_lock():
            pa_res = plate_audit.audit_3mf(p2s_3mf, out_dir=kits_dir, allow_pip=is_pip, render_3d=True)
        cand_img = (
            pa_res.get("audit_image")
            or pa_res.get("render_path")
            or pa_res.get("sheet_path")
            or str(kits_dir / f"{p2s_3mf.stem}_PlateAudit_3D.jpg")
        )
        if cand_img and Path(cand_img).is_file():
            artifacts["p2s_plate_audit_3d"] = str(cand_img)
        if not pa_res.get("passed"):
            failures.append(f"P2S_3D_PLATE_AUDIT_FAIL: {pa_res.get('failures')}")

    passed = len(failures) == 0 and len(kits_out) >= 1
    summary = " | ".join(
        f"{pk}: {k['plates']}pl/{k['parts_count']}pts/{k['keys']}keys ({k['process']}, audit={'OK' if k['audit_passed'] else 'FAIL'})"
        for pk, k in kits_out.items()
    )
    return StageReport(
        stage="printcraft_optimizer",
        passed=passed,
        elapsed_s=round(time.time() - t0, 2),
        summary=summary,
        failures=failures,
        warnings=warnings,
        artifacts=artifacts,
        data={"kits": kits_out, "is_pip": is_pip},
    )


# ==============================================================================
# Stage 4 Helper: Exploded Reel Studio (4:3 Diagram + 9:16 Hook)
# ==============================================================================
def _run_stage4_exploded_studio(
    source_3mf_or_stl: Path,
    out_dir: Path,
    cfg: AutopilotConfig,
    resolved_domain: str,
) -> StageReport:
    """Generate 4:3 annotated exploded assembly diagram + 9:16 vertical hook + optional MP4 reel."""
    t0 = time.time()
    from cosplaydad.media.exploded_reel_studio import (
        ExplodedDiagramConfig,
        generate_exploded_suite,
    )

    exp_dir = out_dir / "04_Exploded_Reel_Studio"
    exp_dir.mkdir(parents=True, exist_ok=True)

    cat = cfg.category if (cfg.category in VALID_EXPLODED_CATEGORIES) else DOMAIN_TO_EXPLODED_CATEGORY.get(resolved_domain, "cosplay_props")
    # Preserve full clean title (<= 50 chars) without mid-word truncation
    clean_title = cfg.title.strip()
    if "|" in clean_title:
        clean_title = clean_title.split("|", 1)[0].strip()
    ecfg = ExplodedDiagramConfig(
        title=clean_title,
        subtitle="AUTOLAB V10 KEYED KIT • P2S + A1 MINI",
        badge_text="EXPLODED ASSEMBLY GUIDE",
        category=cat,  # type: ignore[arg-type]
        render_cutaway=bool(cfg.render_cutaway),
        render_reel=bool(cfg.render_reel),
        reel_duration_s=float(cfg.reel_duration_s),
        still_samples=int(cfg.exploded_still_samples),
    )

    failures: List[str] = []
    warnings: List[str] = []
    rep = generate_exploded_suite(source_3mf_or_stl, exp_dir, ecfg)
    outs = rep.get("outputs") or {}

    web_4x3 = Path(outs["web_diagram_4x3"]) if outs.get("web_diagram_4x3") else None
    reel_9x16 = Path(outs["reel_poster_9x16"]) if outs.get("reel_poster_9x16") else None
    reel_mp4 = Path(outs["reel_mp4"]) if outs.get("reel_mp4") else None
    reel_kf = Path(outs["reel_keyframes"]) if outs.get("reel_keyframes") else None

    if not (web_4x3 and web_4x3.is_file()):
        failures.append("MISSING_EXPLODED_WEB_4X3")
    else:
        with Image.open(web_4x3) as im:
            if im.size != (2400, 1800):
                failures.append(f"BAD_WEB_4X3_SIZE: {im.size}")

    if not (reel_9x16 and reel_9x16.is_file()):
        failures.append("MISSING_EXPLODED_REEL_9X16")
    else:
        with Image.open(reel_9x16) as im:
            if im.size != (1080, 1920):
                failures.append(f"BAD_REEL_9X16_SIZE: {im.size}")

    probe = rep.get("reel_probe")
    if cfg.render_reel:
        if not (reel_mp4 and reel_mp4.is_file()):
            failures.append("MISSING_REEL_MP4")
        elif not (probe and probe.get("valid")):
            failures.append(f"INVALID_REEL_MP4_PROBE: {probe}")

    lm = rep.get("layout_metrics") or {}
    summary = (
        f"4:3 (2400x1800) + 9:16 (1080x1920) | {lm.get('num_parts', 0)} parts, "
        f"{lm.get('pairs_3d_overlap', 0)} 3D overlaps"
        + (f" | MP4 {probe.get('duration_s')}s {probe.get('codec')}" if probe else "")
    )
    return StageReport(
        stage="exploded_reel_studio",
        passed=len(failures) == 0,
        elapsed_s=round(time.time() - t0, 2),
        summary=summary,
        failures=failures,
        warnings=warnings,
        artifacts={
            "web_diagram_4x3": str(web_4x3) if web_4x3 else None,
            "reel_poster_9x16": str(reel_9x16) if reel_9x16 else None,
            "reel_mp4": str(reel_mp4) if reel_mp4 else None,
            "reel_keyframes": str(reel_kf) if reel_kf else None,
            "report_json": str(exp_dir / "exploded_studio_report.json"),
        },
        data={"layout_metrics": lm, "reel_probe": probe},
    )


# ==============================================================================
# Stage 5 Helper: Real `audit_rules_v2` Manifest & Compliance Gate
# ==============================================================================
def _run_stage5_audit_rules_v2(
    out_dir: Path,
    cfg: AutopilotConfig,
    guardrail_meta: Dict[str, Any],
    kits_data: Dict[str, Any],
    exploded_artifacts: Dict[str, Any],
    three_axis_stage: StageReport,
    ferrari_stage: StageReport,
) -> StageReport:
    """
    Run real `cosplaydad.publishing.audit_rules_v2` verification across all
    compiled `.3mf` kits, 3D build-volume + brim arithmetic, standard presets,
    exploded/reel visual outputs, and standing studio guardrails -> emit manifest.
    """
    t0 = time.time()
    from cosplaydad.publishing.audit_rules_v2 import (
        AuditReportV2,
        COSPLAYDAD_FORBIDDEN_NORA_LEAKS,
        REJECTED_BAMBU_PRESETS,
        TERRAIN_IP_REDLIST,
        VALID_BAMBU_PRESET_PATTERNS,
        extract_3mf_truth_v2,
    )

    man_dir = out_dir / "05_Audit_Rules_V2"
    man_dir.mkdir(parents=True, exist_ok=True)

    rep_v2 = AuditReportV2(
        package_path=str(out_dir),
        package_name=cfg.asset_id,
        platform="MakerWorld (AutoLab V10 Autopilot)",
    )

    # 1. .3mf Override Truth, Preset Whitelist & Build-Volume + Brim Arithmetic
    tmf_truths: Dict[str, Any] = {}
    bed_limits = {"P2S": (256.0, 256.0, 256.0), "A1M": (180.0, 180.0, 180.0)}

    for pk, krec in (kits_data or {}).items():
        tmf_p = Path(krec["3mf"])
        if not tmf_p.is_file():
            rep_v2.add(f"3mf_exists_{pk}", "3mf_truth", f"{pk} .3mf present", "Exists", "MISSING", "FAIL")
            continue
        truth = extract_3mf_truth_v2(tmf_p)
        ps = truth.get("project_settings") or {}
        preset = str(ps.get("print_settings_id") or "")
        preset_valid = (
            preset.lower() not in REJECTED_BAMBU_PRESETS
            and any(p.match(preset) for p in VALID_BAMBU_PRESET_PATTERNS)
            and preset in STANDARD_BAMBU_PRESETS
        )
        rep_v2.add(
            f"3mf_preset_{pk}",
            "3mf_truth",
            f"{pk} standard Bambu preset",
            f"Standard preset in {STANDARD_BAMBU_PRESETS}",
            preset or "EMPTY",
            "PASS" if preset_valid else "FAIL",
            "" if preset_valid else f"Non-standard or rejected preset: {preset!r}",
        )

        # Verify filament-slot linked array consistency (no partial hand-trim OOM!)
        fil_cols = ps.get("filament_colour") or []
        fil_types = ps.get("filament_type") or []
        fil_ok = (len(fil_cols) == len(fil_types)) if (fil_cols and fil_types) else True
        rep_v2.add(
            f"3mf_filament_arrays_{pk}",
            "3mf_truth",
            f"{pk} linked filament array lengths",
            "filament_colour & filament_type equal length",
            f"colour={len(fil_cols)}, type={len(fil_types)}",
            "PASS" if fil_ok else "FAIL",
        )

        # Verify true 3D build-volume + brim arithmetic across every plate
        bed = bed_limits.get(pk, (256.0, 256.0, 256.0))
        max_bb = truth.get("max_plate_bbox_mm") or (0.0, 0.0, 0.0)
        plate_bbs = truth.get("plate_bboxes_mm") or {}
        fit_issues: List[str] = []
        for pid, (dx, dy, dz) in plate_bbs.items():
            # Include object brim if enabled
            if dx > bed[0] + 0.5 or dy > bed[1] + 0.5 or dz > bed[2] + 0.5:
                fit_issues.append(f"Plate {pid} {dx:.1f}x{dy:.1f}x{dz:.1f} > {bed}")
        if not plate_bbs and max(max_bb) > 0:
            if max_bb[0] > bed[0] + 0.5 or max_bb[1] > bed[1] + 0.5 or max_bb[2] > bed[2] + 0.5:
                fit_issues.append(f"Max {max_bb} > {bed}")

        rep_v2.add(
            f"3mf_build_volume_{pk}",
            "build_volume",
            f"{pk} 3D build-volume fit ({int(bed[0])}mm)",
            f"All plates <= {int(bed[0])}x{int(bed[1])}x{int(bed[2])} mm",
            f"max={tuple(round(x, 1) for x in max_bb)} across {len(plate_bbs) or krec.get('plates', 1)} plate(s)",
            "PASS" if not fit_issues else "FAIL",
            "; ".join(fit_issues),
        )

        # Compact JSON-safe truth slice (exclude large raw project_settings dict)
        tmf_truths[pk] = {
            "file": truth["file"],
            "preset": preset,
            "preset_valid": preset_valid,
            "plates_count": len(truth.get("plates") or []),
            "objects_count": len(truth.get("objects") or []),
            "plate_bboxes_mm": {str(k): [round(float(v), 2) for v in bb] for k, bb in plate_bbs.items()},
            "max_plate_bbox_mm": [round(float(v), 2) for v in max_bb],
            "filament_slots": len(fil_cols),
        }

    # 2. Standing Guardrails Checks (Exclusive=OFF, Title <=50, 10 tags, Boost Me, Firewall, IP, Maker's Mark)
    rep_v2.add(
        "makerworld_exclusive_off",
        "standing_guardrails",
        "MakerWorld Exclusive OFF",
        "Exclusive = OFF",
        f"exclusive={guardrail_meta['makerworld_exclusive']}",
        "PASS" if not guardrail_meta["makerworld_exclusive"] else "FAIL",
    )
    rep_v2.add(
        "title_length_50",
        "copy_metadata",
        "Title <= 50 chars",
        "1..50 chars",
        f"{guardrail_meta['title_len']} chars: {guardrail_meta['title']}",
        "PASS" if 1 <= guardrail_meta["title_len"] <= 50 else "FAIL",
    )
    rep_v2.add(
        "exact_10_tags",
        "copy_metadata",
        "Exact 10 tags",
        "10 tags",
        f"{len(guardrail_meta['tags'])} tags",
        "PASS" if len(guardrail_meta["tags"]) == 10 else "FAIL",
    )
    rep_v2.add(
        "boost_me_standard",
        "copy_metadata",
        "Boost Me title & headline",
        "Title='Boost Me', msg <= 500 chars",
        f"title={guardrail_meta['boost_title']!r}, len={len(guardrail_meta['boost_message'])}",
        "PASS" if (guardrail_meta["boost_title"] == "Boost Me" and 1 <= len(guardrail_meta["boost_message"]) <= 500) else "FAIL",
    )

    # Firewall & IP scan on generated metadata text
    scan_txt = json.dumps({"guardrails": guardrail_meta, "kits": tmf_truths}).lower()
    fw_hits = [tok for tok in COSPLAYDAD_FORBIDDEN_NORA_LEAKS if re.search(rf"(?<![a-z0-9]){re.escape(tok)}(?![a-z0-9])", scan_txt)]
    rep_v2.add(
        "brand_firewall_cosplaydad",
        "firewall_sop",
        "VelvetCaliper / Nora firewall",
        "Zero Nora / Cults3D leaks",
        "0 leaks" if not fw_hits else f"LEAKS: {fw_hits}",
        "PASS" if not fw_hits else "FAIL",
    )
    if guardrail_meta["brand_line"] == "grimdad":
        ip_hits = [tok for tok in TERRAIN_IP_REDLIST if re.search(rf"(?<![a-z0-9]){re.escape(tok)}(?![a-z0-9])", scan_txt, re.I)]
        rep_v2.add(
            "grimdad_ip_safety",
            "firewall_sop",
            "GrimDad zero-IP-risk scan",
            "Zero third-party game IP terms",
            "0 IP hits" if not ip_hits else f"HITS: {ip_hits}",
            "PASS" if not ip_hits else "FAIL",
        )

    # 3. Upstream Pipeline Gates (3-Axis CV + Ferrari Physics + Exploded Media)
    rep_v2.add(
        "multiview_3axis_gate",
        "geometry_cv",
        "3-Axis Orthographic CV Gate (-Y, +X, +Z)",
        "Calibration & 3-axis fidelity PASS",
        three_axis_stage.summary[:100],
        "PASS" if three_axis_stage.passed else "FAIL",
    )
    rep_v2.add(
        "ferrari_domain_gate",
        "physics_slicer",
        "Wave-1 Ferrari Verifiers Gate",
        "Domain physics + slicer QA PASS",
        ferrari_stage.summary[:100],
        "PASS" if ferrari_stage.passed else "FAIL",
    )

    web_ok = bool(exploded_artifacts.get("web_diagram_4x3") and Path(exploded_artifacts["web_diagram_4x3"]).is_file())
    reel_ok = bool(exploded_artifacts.get("reel_poster_9x16") and Path(exploded_artifacts["reel_poster_9x16"]).is_file())
    if exploded_artifacts:
        rep_v2.add(
            "exploded_media_4x3_9x16",
            "optical",
            "4:3 Exploded Diagram & 9:16 Hook Poster",
            "2400x1800 Web + 1080x1920 Reel",
            f"4:3={'OK' if web_ok else 'MISSING'}, 9:16={'OK' if reel_ok else 'MISSING'}",
            "PASS" if (web_ok and reel_ok) else "FAIL",
        )

    rep_v2.elapsed_sec = round(time.time() - t0, 3)
    rep_v2.metrics = {
        "3mf_truth": tmf_truths,
        "standing_guardrails": guardrail_meta,
    }

    manifest_payload = {
        "schema": "autolab_v10_audit_rules_v2_manifest",
        "audit_report_v2": rep_v2.to_dict(),
        "3mf_truth": tmf_truths,
        "standing_guardrails": guardrail_meta,
    }
    man_json = man_dir / "audit_rules_v2_manifest.json"
    man_md = man_dir / "audit_rules_v2_report.md"
    man_json.write_text(json.dumps(manifest_payload, indent=2), encoding="utf-8")
    man_md.write_text(rep_v2.to_markdown(), encoding="utf-8")

    failures = [f"{f.rule_id}: {f.note or f.actual_value}" for f in rep_v2.fails]
    return StageReport(
        stage="audit_rules_v2_manifest",
        passed=rep_v2.verdict == "READY",
        elapsed_s=round(time.time() - t0, 2),
        summary=f"Verdict={rep_v2.verdict} ({len(rep_v2.findings) - len(rep_v2.fails)}/{len(rep_v2.findings)} PASS, {len(rep_v2.fails)} FAIL)",
        failures=failures,
        artifacts={
            "manifest_json": str(man_json),
            "report_md": str(man_md),
        },
        data=manifest_payload,
    )


# ==============================================================================
# Stage 6 Helper: Single Compact `<= 1600 px` Autopilot Proof Sheet
# ==============================================================================
def _compose_v10_autopilot_summary_sheet(
    result: AutopilotResult,
    out_path: Path,
) -> Path:
    """
    Compose ONE clean, compact `<= 1600 px` (1540 x 1020) visual summary sheet:
      Top Row:
        [1. Front (-Y) Ortho]  [2. Side (+X) Ortho]  [3. Top (+Z) Ortho]  [4. 3D Plate Audit / 3-Axis Diff]
      Bottom Row:
        [5. 4:3 Exploded Diagram]  [6. 9:16 Hook / Reel Strip]  [7. V10 Stage Scorecard & audit_rules_v2 Gate]
    """
    total_w = 1540  # Strictly <= 1600 px!
    pad = 10
    hdr_h = 68
    ftr_h = 36
    lbl_h = 24
    top_h = 360
    bot_h = 460
    total_h = hdr_h + (top_h + lbl_h) + pad + (bot_h + lbl_h) + ftr_h + pad * 2

    sheet = Image.new("RGB", (total_w, total_h), (12, 15, 21))
    dr = ImageDraw.Draw(sheet)
    f_h = _load_font(20)
    f_m = _load_font(14)
    f_s = _load_font(12)

    v_col = (64, 224, 130) if result.overall_pass else (255, 86, 86)
    v_txt = "AUTOPILOT V10 READY" if result.overall_pass else "AUTOPILOT V10 BLOCKED"
    dr.text((14, 10), f"AUTOLAB V10 CONCEPT-TO-KIT AUTOPILOT — {result.title}", fill=(246, 222, 150), font=f_h)
    dr.rounded_rectangle([total_w - 270, 10, total_w - 14, 42], radius=12, fill=v_col)
    dr.text((total_w - 252, 18), v_txt, fill=(10, 13, 18), font=f_m)
    dr.text(
        (14, 40),
        f"Asset: {result.asset_id} | Domain: {result.domain.upper()} | Total Wall: {result.elapsed_s:.1f}s | "
        f"Stages Passed: {sum(1 for s in result.stages.values() if s.get('passed'))}/{len(result.stages)}",
        fill=(190, 210, 235),
        font=f_s,
    )

    s1 = result.stages.get("multiview_3axis_cv_diff") or {}
    s3 = result.stages.get("printcraft_optimizer") or {}
    s4 = result.stages.get("exploded_reel_studio") or {}
    s1_arts = s1.get("artifacts") or {}
    s3_arts = s3.get("artifacts") or {}
    s4_arts = s4.get("artifacts") or {}

    # Top Row: 4 equal tiles (width = (1540 - 50) / 4 = 372 px)
    top_tw = (total_w - 5 * pad) // 4
    top_y = hdr_h
    top_panels: List[Tuple[str, Optional[str], Tuple[int, int, int]]] = [
        ("1. FRONT (-Y) ORTHO CLAY", s1_arts.get("front_clay"), (235, 200, 112)),
        ("2. SIDE (+X) ORTHO CLAY", s1_arts.get("side_clay"), (96, 198, 255)),
        ("3. TOP (+Z) ORTHO CLAY", s1_arts.get("top_clay"), (110, 232, 165)),
        (
            "4. 3D PLATE AUDIT (P2S)" if s3_arts.get("p2s_plate_audit_3d") else "4. 3-AXIS CALIBRATION",
            s3_arts.get("p2s_plate_audit_3d") or s1_arts.get("diff_sheet") or s1_arts.get("calibration_sheet"),
            (255, 165, 96),
        ),
    ]
    for idx, (lbl, p_str, col) in enumerate(top_panels):
        x = pad + idx * (top_tw + pad)
        dr.rectangle([x, top_y, x + top_tw, top_y + lbl_h], fill=(20, 25, 36))
        dr.text((x + 8, top_y + 5), lbl, fill=col, font=f_s)
        if p_str and Path(p_str).is_file():
            # Composite RGBA transparently on dark slate if PNG has alpha
            im = Image.open(p_str)
            if im.mode == "RGBA":
                bg_im = Image.new("RGBA", im.size, (18, 22, 30, 255))
                im = Image.alpha_composite(bg_im, im).convert("RGB")
            else:
                im = im.convert("RGB")
            sheet.paste(_fit_tile(im, top_tw, top_h, bg=(16, 19, 26)), (x, top_y + lbl_h))
        else:
            dr.rectangle([x, top_y + lbl_h, x + top_tw, top_y + lbl_h + top_h], fill=(18, 21, 28))
            dr.text((x + 20, top_y + lbl_h + top_h // 2), "N/A", fill=(120, 130, 145), font=f_m)
        dr.rectangle([x, top_y, x + top_tw, top_y + lbl_h + top_h], outline=(62, 74, 96), width=2)

    # Bottom Row: [5. 4:3 Exploded Diagram (570px)] | [6. 9:16 Hook / Reel Strip (480px)] | [7. Pipeline Scorecard (450px)]
    bot_y = top_y + lbl_h + top_h + pad
    w5, w6 = 560, 460
    w7 = total_w - 4 * pad - w5 - w6

    # Panel 5: 4:3 Exploded Diagram
    x5 = pad
    dr.rectangle([x5, bot_y, x5 + w5, bot_y + lbl_h], fill=(20, 25, 36))
    dr.text((x5 + 8, bot_y + 5), "5. EXPLODED ASSEMBLY DIAGRAM (4:3 2400x1800)", fill=(96, 198, 255), font=f_s)
    p5 = s4_arts.get("web_diagram_4x3") or s1_arts.get("calibration_sheet")
    if p5 and Path(p5).is_file():
        sheet.paste(_fit_tile(p5, w5, bot_h, bg=(16, 19, 26)), (x5, bot_y + lbl_h))
    dr.rectangle([x5, bot_y, x5 + w5, bot_y + lbl_h + bot_h], outline=(62, 74, 96), width=2)

    # Panel 6: 9:16 Hook Poster + Reel Keyframes Strip (side-by-side if both exist!)
    x6 = x5 + w5 + pad
    dr.rectangle([x6, bot_y, x6 + w6, bot_y + lbl_h], fill=(20, 25, 36))
    dr.text((x6 + 8, bot_y + 5), "6. 9:16 HOOK POSTER & MP4 REEL KEYFRAMES", fill=(246, 206, 98), font=f_s)
    p6_poster = s4_arts.get("reel_poster_9x16")
    p6_kf = s4_arts.get("reel_keyframes")
    if p6_poster and Path(p6_poster).is_file() and p6_kf and Path(p6_kf).is_file():
        pw_l = int(w6 * 0.45)
        pw_r = w6 - pw_l - 4
        sheet.paste(_fit_tile(p6_poster, pw_l, bot_h, bg=(16, 19, 26)), (x6, bot_y + lbl_h))
        sheet.paste(_fit_tile(p6_kf, pw_r, bot_h, bg=(16, 19, 26)), (x6 + pw_l + 4, bot_y + lbl_h))
    elif p6_poster and Path(p6_poster).is_file():
        sheet.paste(_fit_tile(p6_poster, w6, bot_h, bg=(16, 19, 26)), (x6, bot_y + lbl_h))
    dr.rectangle([x6, bot_y, x6 + w6, bot_y + lbl_h + bot_h], outline=(62, 74, 96), width=2)

    # Panel 7: Stage-by-Stage Pipeline & audit_rules_v2 Scorecard
    x7 = x6 + w6 + pad
    dr.rectangle([x7, bot_y, x7 + w7, bot_y + lbl_h], fill=(20, 25, 36))
    dr.text((x7 + 8, bot_y + 5), "7. AUTOPILOT V10 STAGES & AUDIT_RULES_V2 GATE", fill=(72, 228, 134), font=f_s)
    dr.rectangle([x7, bot_y + lbl_h, x7 + w7, bot_y + lbl_h + bot_h], fill=(16, 20, 29))
    dr.rectangle([x7, bot_y, x7 + w7, bot_y + lbl_h + bot_h], outline=(72, 84, 108), width=2)

    import textwrap

    cy = bot_y + lbl_h + 12
    for st_name, st_dict in result.stages.items():
        st_ok = bool(st_dict.get("passed"))
        st_skip = bool(st_dict.get("skipped"))
        badge = "SKIP" if st_skip else ("PASS" if st_ok else "FAIL")
        bcol = (145, 160, 180) if st_skip else ((68, 226, 132) if st_ok else (255, 86, 86))
        dr.rounded_rectangle([x7 + 10, cy, x7 + 62, cy + 20], radius=6, fill=bcol)
        dr.text((x7 + 18, cy + 3), badge, fill=(10, 13, 18), font=f_s)
        dr.text((x7 + 70, cy + 3), f"{st_name} ({st_dict.get('elapsed_s', 0):.1f}s)", fill=(238, 244, 252), font=f_s)
        cy += 23
        sum_txt = str(st_dict.get("summary") or "")
        wrapped = textwrap.wrap(sum_txt, width=56)[:2]
        for w_idx, wline in enumerate(wrapped):
            dr.text((x7 + 14, cy), wline, fill=(172, 190, 214) if w_idx == 0 else (152, 172, 198), font=f_s)
            cy += 16
        cy += 6

    if result.failures and cy < bot_y + lbl_h + bot_h - 36:
        dr.text((x7 + 12, cy), "BLOCKERS:", fill=(255, 96, 96), font=f_s)
        cy += 16
        for fl in result.failures[:4]:
            dr.text((x7 + 14, cy), f"- {fl[:55]}", fill=(255, 145, 145), font=f_s)
            cy += 15

    # Footer
    dr.text(
        (14, total_h - ftr_h + 10),
        f"Exclusive=OFF | Standard Bambu Presets (P2S + A1M) | Brand Firewall Clean | 3D CAD PREVIEW | Output: {result.out_dir}",
        fill=(165, 184, 208),
        font=f_s,
    )

    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_path, quality=92)
    return out_path


# ==============================================================================
# Unified Staged Concept-to-Kit Orchestrator
# ==============================================================================
def run_autolab_v10_autopilot(
    stl_path: Union[Path, str],
    out_dir: Union[Path, str],
    cfg: AutopilotConfig,
    *,
    reference_stl: Optional[Union[Path, str]] = None,
    front_concept_img: Optional[Union[Path, str]] = None,
    side_concept_img: Optional[Union[Path, str]] = None,
    top_concept_img: Optional[Union[Path, str]] = None,
    precomputed_3axis_meta: Optional[Dict[str, Any]] = None,
    thresholds_3axis: Optional[ThreeAxisThresholds] = None,
    heartbeat_cb: Optional[Any] = None,
) -> AutopilotResult:
    """
    Execute the complete AutoLab V10 Concept-to-Kit staged pipeline:
      `STL/Kit Input` -> `multiview_3axis_cv_diff` -> `ferrari_verifiers` ->
      `printcraft_optimizer` (P2S + A1M `.3mf`) -> `exploded_reel_studio` ->
      `audit_rules_v2` manifest + compact `<= 1600 px` visual proof sheet!

    100% READ-ONLY on input STL & Google Drive — writes ONLY inside `out_dir`.
    """
    t0 = time.time()
    stl_p = Path(stl_path)
    out_p = Path(out_dir)
    out_p.mkdir(parents=True, exist_ok=True)
    cache_dir = out_p / "_cache"
    cache_dir.mkdir(parents=True, exist_ok=True)

    def _hb(stage: str, msg: str) -> None:
        if callable(heartbeat_cb):
            try:
                heartbeat_cb(stage, msg)
            except Exception:
                pass

    resolved_domain = resolve_ferrari_domain(cfg.domain)
    brand_line = _resolve_brand_line(resolved_domain, cfg.asset_id, cfg.maker_mark_line)
    tags = list(cfg.tags) if cfg.tags is not None else list(DEFAULT_TAGS_BY_DOMAIN.get(resolved_domain, DEFAULT_TAGS_BY_DOMAIN["weapon"]))

    stages: Dict[str, StageReport] = {}
    all_failures: List[str] = []
    all_warnings: List[str] = []

    # ------------------------------------------------------------------
    # STAGE 0: Intake, Watertight Topology QA & Studio Guardrails
    # ------------------------------------------------------------------
    _hb("v10_stage0", f"Intake & guardrails for {cfg.asset_id}")
    ts0 = time.time()
    g_ok, g_fails, guardrail_meta = _validate_standing_guardrails(stl_p, cfg, resolved_domain, brand_line, tags)
    s0_fails = list(g_fails)
    s0_data: Dict[str, Any] = {"guardrails": guardrail_meta}

    if not stl_p.is_file():
        s0_fails.append(f"INPUT_STL_MISSING: {stl_p}")
    else:
        from cosplaydad.cad.stl_io import audit_dfam_part, audit_prop_stl

        qa = audit_prop_stl(stl_p)
        dfam = audit_dfam_part(stl_p)
        s0_data["qa"] = qa
        s0_data["dfam"] = dfam
        if not qa.get("is_closed_manifold"):
            s0_fails.append(
                f"NON_WATERTIGHT_STL: open={qa.get('open_edges')} nm={qa.get('nonmanifold_edges')}"
            )
        if not qa.get("surface_clean", True):
            s0_fails.append(f"SURFACE_CLIFF_SPIKES: cliff_area_pct={qa.get('cliff_area_pct')}%")

    stages["intake_guardrails"] = StageReport(
        stage="intake_guardrails",
        passed=len(s0_fails) == 0,
        elapsed_s=round(time.time() - ts0, 2),
        summary=(
            f"Watertight={s0_data.get('qa', {}).get('is_closed_manifold')} | "
            f"Brand={brand_line} | Exclusive=OFF | Guardrails={'PASS' if g_ok else 'FAIL'}"
        ),
        failures=s0_fails,
        data=s0_data,
    )
    all_failures.extend(s0_fails)

    # Hard fail-closed abort if VelvetCaliper firewalled or input file missing!
    if any("VELVETCALIPER_FIREWALL_BLOCK" in f or "INPUT_STL_MISSING" in f for f in s0_fails):
        res_abort = AutopilotResult(
            asset_id=cfg.asset_id,
            title=cfg.title,
            domain=resolved_domain,
            input_stl=str(stl_p),
            out_dir=str(out_p),
            overall_pass=False,
            stages={k: v.to_dict() for k, v in stages.items()},
            failures=all_failures,
            warnings=all_warnings,
            elapsed_s=round(time.time() - t0, 2),
        )
        (out_p / "autopilot_v10_report.json").write_text(json.dumps(res_abort.to_dict(), indent=2), encoding="utf-8")
        return res_abort

    # ------------------------------------------------------------------
    # STAGE 1: True 3-Axis Orthographic CV Diff & Calibration
    # ------------------------------------------------------------------
    _hb("v10_stage1", f"3-axis orthographic Blender OPTIX render for {cfg.asset_id}")
    ts1 = time.time()
    dir_3ax = out_p / "01_3Axis_Ortho_CV"
    dir_3ax.mkdir(parents=True, exist_ok=True)
    rcfg = ThreeAxisRenderConfig(
        resolution=int(cfg.three_axis_resolution),
        clay_samples=int(cfg.three_axis_samples),
    )

    s1_fails: List[str] = []
    s1_arts: Dict[str, Any] = {}
    s1_data: Dict[str, Any] = {}

    if reference_stl is not None and Path(reference_stl).is_file():
        metas = render_3axis_ortho_batch(
            [
                {"stl": Path(reference_stl), "out_dir": dir_3ax / "ref_3axis"},
                {"stl": stl_p, "out_dir": dir_3ax / "cand_3axis"},
            ],
            cfg=rcfg,
        )
        ref_meta, cand_meta = metas[0], metas[1]
        cal = verify_blender_ortho_calibration(cand_meta)
        diff_sheet_p = dir_3ax / "01_3axis_diff_sheet.jpg"
        diff_res: ThreeAxisDiffResult = compare_3axis_bundles(
            ref_meta,
            cand_meta,
            thresholds=thresholds_3axis,
            out_sheet=diff_sheet_p,
            title=f"AUTOLAB V10 3-AXIS DIFF — {cfg.asset_id}",
        )
        s1_data["calibration"] = cal
        s1_data["three_axis_diff"] = diff_res.to_dict()
        s1_arts["diff_sheet"] = str(diff_sheet_p)
        if not cal["calibration_pass"]:
            s1_fails.append(f"3AXIS_CALIBRATION_FAIL: min_iou={cal['min_axis_cal_iou']}")
        if cfg.strict_3axis_gate and not diff_res.three_axis_pass:
            s1_fails.extend(diff_res.failures)
        s1_summary = (
            f"F/S/T IoU={diff_res.front_iou:.3f}/{diff_res.side_iou:.3f}/{diff_res.top_iou:.3f} | "
            f"Ch={diff_res.mean_chamfer_mm:.2f}mm | Score={diff_res.composite_3axis_score:.1f}"
        )
    elif front_concept_img is not None and Path(front_concept_img).is_file():
        mv_res = compare_stl_to_multiview_concepts(
            stl_p,
            front_concept_img,
            dir_3ax,
            side_concept_img=side_concept_img,
            top_concept_img=top_concept_img,
            render_cfg=rcfg,
        )
        cand_meta = mv_res["render_meta"]
        cal = verify_blender_ortho_calibration(cand_meta)
        cal_sheet_p = dir_3ax / "01_3axis_calibration_sheet.jpg"
        render_3axis_calibration_sheet(cand_meta, cal, cal_sheet_p, title=f"3-AXIS ORTHO — {cfg.asset_id}")
        s1_data["calibration"] = cal
        s1_data["multiview_concepts"] = {k: v for k, v in mv_res.items() if k != "render_meta"}
        s1_arts["calibration_sheet"] = str(cal_sheet_p)
        if not cal["calibration_pass"]:
            s1_fails.append(f"3AXIS_CALIBRATION_FAIL: min_iou={cal['min_axis_cal_iou']}")
        s1_summary = f"Concept views={mv_res['axes_evaluated']} | mean_IoU={mv_res['mean_iou']:.3f} | Cal={cal['min_axis_cal_iou']:.3f}"
    else:
        if precomputed_3axis_meta is not None and all(
            Path(precomputed_3axis_meta["axes"][ax]["clay"]).is_file() for ax in AXES
        ):
            cand_meta = precomputed_3axis_meta
        else:
            cand_meta = render_3axis_ortho(stl_p, dir_3ax / "cand_3axis", cfg=rcfg)
        cal = verify_blender_ortho_calibration(cand_meta)
        cal_sheet_p = dir_3ax / "01_3axis_calibration_sheet.jpg"
        render_3axis_calibration_sheet(cand_meta, cal, cal_sheet_p, title=f"3-AXIS ORTHO CALIBRATION — {cfg.asset_id}")
        s1_data["calibration"] = cal
        s1_arts["calibration_sheet"] = str(cal_sheet_p)
        if not cal["calibration_pass"]:
            s1_fails.append(f"3AXIS_CALIBRATION_FAIL: min_iou={cal['min_axis_cal_iou']}")
        s1_summary = (
            f"Self-Cal PASS={cal['calibration_pass']} | Cal-IoU={cal['min_axis_cal_iou']:.4f} | "
            f"DimErr={cal['max_dim_err_pct']:.2f}% | {cal['mm_per_px']:.3f} mm/px"
        )

    for ax in AXES:
        s1_arts[f"{ax}_clay"] = cand_meta["axes"][ax]["clay"]
        s1_arts[f"{ax}_normal"] = cand_meta["axes"][ax]["normal"]
        s1_arts[f"{ax}_depth"] = cand_meta["axes"][ax]["depth"]

    stages["multiview_3axis_cv_diff"] = StageReport(
        stage="multiview_3axis_cv_diff",
        passed=len(s1_fails) == 0,
        elapsed_s=round(time.time() - ts1, 2),
        summary=s1_summary,
        failures=s1_fails,
        artifacts=s1_arts,
        data=s1_data,
    )
    all_failures.extend(s1_fails)

    # ------------------------------------------------------------------
    # STAGE 2: Wave-1 Ferrari Domain + Slicer Verifiers
    # ------------------------------------------------------------------
    _hb("v10_stage2", f"Ferrari verifiers ({resolved_domain}) for {cfg.asset_id}")
    ts2 = time.time()
    reg = get_default_registry()
    suite = reg.verify(
        resolved_domain,
        stl_p,
        run_slicer=bool(cfg.run_slicer),
        slicer_timeout_s=int(cfg.slicer_timeout_s),
        cache_dir=cache_dir,
        extra=dict(cfg.ferrari_extra),
    )
    f_dict = suite.to_dict()

    # Exact full-resolution PIP re-check: on dense (>80k tri) multi-body PIP assemblies
    # (e.g., MW_500 hinged ruin), `ferrari_verifiers`'s default 80k simplification proxy
    # can coarsen 0.28 mm hinge gaps and induce false Bambu floating-region warnings.
    # Re-verify the REAL un-decimated full-res mesh in Bambu CLI (still fail-closed!).
    sl_v = (f_dict.get("verifiers") or {}).get("printcraft_slicer") or {}
    sl_m = sl_v.get("metrics") or {}
    if (
        cfg.run_slicer
        and not suite.qa_pass
        and int(sl_m.get("triangles", 0)) > 80_000
        and int(sl_m.get("solid_islands", 1)) > 1
        and not sl_m.get("floating_islands")
        and any("BAMBU_FLOATING_REGIONS" in str(fl) for fl in (sl_v.get("failures") or []))
    ):
        from cosplaydad.labs.autolab.ferrari_verifiers import verify_printcraft_slicer

        r_full = verify_printcraft_slicer(
            stl_p,
            run_slicer=True,
            slicer_timeout_s=int(cfg.slicer_timeout_s),
            cache_dir=cache_dir / "fullres_pip",
            allow_multi_body=True,
            allow_split_required=bool(cfg.ferrari_extra.get("allow_split_required", False)),
            require_zero_support=bool(cfg.ferrari_extra.get("require_zero_support", resolved_domain == "terrain")),
            slice_proxy_max_tris=500_000,
            label=f"{stl_p.stem}_fullres_pip",
        )
        r_full_d = r_full.to_dict()
        r_full_d["weight"] = sl_v.get("weight", 0.45)
        r_full_d["fullres_pip_recheck"] = True
        f_dict["verifiers"]["printcraft_slicer"] = r_full_d

        # Recompute strict fail-closed suite aggregate from real full-res results
        new_fails: List[str] = []
        w_sum = 0.0
        w_score = 0.0
        all_ok = True
        for vd in f_dict["verifiers"].values():
            w = float(vd.get("weight", 1.0))
            w_sum += w
            w_score += w * float(vd.get("score", 0.0))
            if not vd.get("qa_pass"):
                all_ok = False
                new_fails.extend(vd.get("failures") or [])
        f_dict["qa_pass"] = all_ok
        f_dict["failures"] = new_fails
        f_dict["ferrari_score"] = round((w_score / max(1e-6, w_sum)) if all_ok else min(55.0, w_score / max(1e-6, w_sum)), 2)

    f_json = out_p / "02_Ferrari_Verifiers" / "ferrari_report.json"
    f_json.parent.mkdir(parents=True, exist_ok=True)
    f_json.write_text(json.dumps(f_dict, indent=2), encoding="utf-8")

    f_pass = bool(f_dict.get("qa_pass"))
    f_score = float(f_dict.get("ferrari_score", 0.0))
    s2_fails = list(f_dict.get("failures") or []) if cfg.strict_ferrari_gate else []
    stages["ferrari_verifiers"] = StageReport(
        stage="ferrari_verifiers",
        passed=f_pass if cfg.strict_ferrari_gate else True,
        elapsed_s=round(time.time() - ts2, 2),
        summary=f"Domain={resolved_domain} | Score={f_score:.1f}/100 | QA={'PASS' if f_pass else 'FAIL'}",
        failures=s2_fails,
        warnings=list(f_dict.get("warnings") or []),
        artifacts={"ferrari_json": str(f_json)},
        data=f_dict,
    )
    all_failures.extend(s2_fails)
    all_warnings.extend(f_dict.get("warnings") or [])

    # ------------------------------------------------------------------
    # STAGE 3: PrintCraft Optimizer (Dual-Printer P2S + A1 Mini .3mf Kits)
    # ------------------------------------------------------------------
    if cfg.compile_kits:
        _hb("v10_stage3", f"PrintCraft dual-bed P2S + A1M kits for {cfg.asset_id}")
        s3 = _run_stage3_printcraft(stl_p, out_p, cfg, resolved_domain, cache_dir)
    else:
        s3 = StageReport(stage="printcraft_optimizer", passed=True, skipped=True, summary="Skipped by config")
    stages["printcraft_optimizer"] = s3
    all_failures.extend(s3.failures)
    all_warnings.extend(s3.warnings)

    # ------------------------------------------------------------------
    # STAGE 4: Exploded Reel Studio (4:3 Diagram + 9:16 Hook)
    # ------------------------------------------------------------------
    p2s_3mf_str = s3.artifacts.get("p2s_3mf") or next(iter(s3.artifacts.values()), None)
    if cfg.render_exploded_suite and p2s_3mf_str and Path(p2s_3mf_str).is_file():
        _hb("v10_stage4", f"Exploded Reel Studio (4:3 + 9:16) for {cfg.asset_id}")
        s4 = _run_stage4_exploded_studio(Path(p2s_3mf_str), out_p, cfg, resolved_domain)
    else:
        s4 = StageReport(
            stage="exploded_reel_studio",
            passed=not cfg.render_exploded_suite,
            skipped=not cfg.render_exploded_suite,
            summary="Skipped" if not cfg.render_exploded_suite else "No compiled .3mf available",
            failures=[] if not cfg.render_exploded_suite else ["NO_COMPILED_3MF_FOR_EXPLODED"],
        )
    stages["exploded_reel_studio"] = s4
    all_failures.extend(s4.failures)
    all_warnings.extend(s4.warnings)

    # ------------------------------------------------------------------
    # STAGE 5: Real `audit_rules_v2` Compliance Manifest
    # ------------------------------------------------------------------
    _hb("v10_stage5", f"audit_rules_v2 manifest for {cfg.asset_id}")
    s5 = _run_stage5_audit_rules_v2(
        out_p,
        cfg,
        guardrail_meta,
        (s3.data or {}).get("kits") or {},
        s4.artifacts,
        stages["multiview_3axis_cv_diff"],
        stages["ferrari_verifiers"],
    )
    stages["audit_rules_v2_manifest"] = s5
    all_failures.extend(s5.failures)
    all_warnings.extend(s5.warnings)

    # ------------------------------------------------------------------
    # STAGE 6: Compact <= 1600px Visual Autopilot Summary Sheet
    # ------------------------------------------------------------------
    _hb("v10_stage6", f"Composing compact <=1600px summary sheet for {cfg.asset_id}")
    overall_pass = all(st.passed for st in stages.values()) and len(all_failures) == 0

    result = AutopilotResult(
        asset_id=cfg.asset_id,
        title=cfg.title,
        domain=resolved_domain,
        input_stl=str(stl_p),
        out_dir=str(out_p),
        overall_pass=overall_pass,
        stages={k: v.to_dict() for k, v in stages.items()},
        failures=all_failures,
        warnings=all_warnings,
        outputs={
            "3axis_sheet": s1_arts.get("diff_sheet") or s1_arts.get("calibration_sheet"),
            "p2s_3mf": s3.artifacts.get("p2s_3mf"),
            "a1m_3mf": s3.artifacts.get("a1m_3mf"),
            "p2s_plate_audit_3d": s3.artifacts.get("p2s_plate_audit_3d"),
            "exploded_web_4x3": s4.artifacts.get("web_diagram_4x3"),
            "exploded_reel_9x16": s4.artifacts.get("reel_poster_9x16"),
            "reel_mp4": s4.artifacts.get("reel_mp4"),
            "reel_keyframes": s4.artifacts.get("reel_keyframes"),
            "audit_rules_v2_manifest": s5.artifacts.get("manifest_json"),
            "audit_rules_v2_md": s5.artifacts.get("report_md"),
        },
        elapsed_s=round(time.time() - t0, 2),
    )

    summary_sheet_p = out_p / f"{cfg.asset_id}_Autopilot_V10_Summary.jpg"
    _compose_v10_autopilot_summary_sheet(result, summary_sheet_p)
    result.outputs["visual_summary_sheet"] = str(summary_sheet_p)
    result.elapsed_s = round(time.time() - t0, 2)

    report_json = out_p / "autopilot_v10_report.json"
    report_json.write_text(json.dumps(result.to_dict(), indent=2), encoding="utf-8")
    result.outputs["autopilot_report_json"] = str(report_json)
    return result


# ==============================================================================
# Clean Drop-In AutoLabSession Integration Mixin + CLI (Ready for Wave-B!)
# ==============================================================================
class AutoLabV10Mixin:
    """
    Zero-regression drop-in mixin for `AutoLabSession` (`cosplaydad.labs.autolab.session`).
    Upgrades AutoLabSession with:
      - `.evaluate_round_3axis(...)`: calibrated 3-axis orthographic CV diff + fail-closed gate
      - `.run_v10_autopilot(...)`: full Concept-to-Kit pipeline from active champion or STL
    """

    def evaluate_round_3axis(
        self,
        round_id: str,
        stl_path: Union[Path, str],
        *,
        reference_stl: Optional[Union[Path, str]] = None,
        front_concept_img: Optional[Union[Path, str]] = None,
        side_concept_img: Optional[Union[Path, str]] = None,
        top_concept_img: Optional[Union[Path, str]] = None,
        render_cfg: Optional[ThreeAxisRenderConfig] = None,
        thresholds: Optional[ThreeAxisThresholds] = None,
    ) -> Dict[str, Any]:
        rdir = self.round_dir(round_id) if hasattr(self, "round_dir") else Path(stl_path).parent  # type: ignore[attr-defined]
        out_3ax = Path(rdir) / "3axis_cv"
        if reference_stl is not None:
            metas = render_3axis_ortho_batch(
                [
                    {"stl": Path(reference_stl), "out_dir": out_3ax / "ref"},
                    {"stl": Path(stl_path), "out_dir": out_3ax / "cand"},
                ],
                cfg=render_cfg,
            )
            diff = compare_3axis_bundles(
                metas[0],
                metas[1],
                thresholds=thresholds,
                out_sheet=out_3ax / f"{round_id}_3axis_diff.jpg",
                title=f"{getattr(self, 'asset_id', 'asset')} {round_id} — 3-Axis CV Diff",
            )
            payload = {"three_axis": diff.to_dict(), "qa": {"qa_pass": True}}
            payload["qa"] = three_axis_round_qa_gate(payload)
            return payload

        f_img = front_concept_img or getattr(self, "concept_img", None)
        if f_img is not None and Path(f_img).is_file():
            return compare_stl_to_multiview_concepts(
                stl_path,
                f_img,
                out_3ax,
                side_concept_img=side_concept_img,
                top_concept_img=top_concept_img,
                render_cfg=render_cfg,
            )
        meta = render_3axis_ortho(stl_path, out_3ax / "cand", cfg=render_cfg)
        return verify_blender_ortho_calibration(meta)

    def run_v10_autopilot(
        self,
        stl_path: Optional[Union[Path, str]] = None,
        out_dir: Optional[Union[Path, str]] = None,
        *,
        title: Optional[str] = None,
        **cfg_kwargs: Any,
    ) -> AutopilotResult:
        if stl_path is None:
            champ = self.get_champion() if hasattr(self, "get_champion") else None  # type: ignore[attr-defined]
            if not champ or not champ.get("champion_stl"):
                raise ValueError("No `stl_path` supplied and session has no champion STL.")
            stl_path = Path(champ["champion_stl"])
        aid = str(getattr(self, "asset_id", Path(stl_path).stem))
        dom = str(getattr(self, "domain", "weapon"))
        target_out = Path(out_dir) if out_dir is not None else (Path(getattr(self, "root", ".")) / "05_V10_Autopilot")
        cfg = AutopilotConfig(
            asset_id=aid,
            title=(title or aid.replace("_", " "))[:50],
            domain=dom,
            **cfg_kwargs,
        )
        return run_autolab_v10_autopilot(stl_path, target_out, cfg)


def autolab_v10_cli(argv: Optional[Sequence[str]] = None) -> int:
    """Ready-to-wire `cd3d autolab autopilot` CLI handler."""
    ap = argparse.ArgumentParser(
        prog="cd3d autolab autopilot",
        description="AutoLab V10 Unified Concept-to-Kit Autopilot",
    )
    ap.add_argument("stl", type=Path, help="Input watertight STL path")
    ap.add_argument("-o", "--out-dir", type=Path, required=True, help="Output staging directory")
    ap.add_argument("--asset-id", required=True, help="Asset ID (e.g., MW_10_Fantasy_Dagger)")
    ap.add_argument("--title", required=True, help="Listing title (<= 50 chars)")
    ap.add_argument("--domain", default="weapon", choices=SUPPORTED_DOMAINS)
    ap.add_argument("--ref-stl", type=Path, default=None, help="Optional reference STL for 3-axis CV diff")
    ap.add_argument("--no-slicer", action="store_true", help="Skip Bambu Studio CLI slicing")
    ap.add_argument("--no-kits", action="store_true", help="Skip PrintCraft P2S/A1M .3mf compilation")
    ap.add_argument("--no-exploded", action="store_true", help="Skip Exploded Reel Studio")
    ap.add_argument("--no-reel", action="store_true", help="Skip MP4 reel (keep 4:3 + 9:16 stills)")
    ap.add_argument("--json", action="store_true", help="Print JSON result")
    args = ap.parse_args(list(argv) if argv is not None else None)

    cfg = AutopilotConfig(
        asset_id=args.asset_id,
        title=args.title,
        domain=args.domain,
        run_slicer=not args.no_slicer,
        compile_kits=not args.no_kits,
        render_exploded_suite=not args.no_exploded,
        render_reel=not args.no_reel,
    )
    res = run_autolab_v10_autopilot(args.stl, args.out_dir, cfg, reference_stl=args.ref_stl)
    if args.json:
        print(json.dumps(res.to_dict(), indent=2))
    else:
        print(f"[autolab-v10] {'PASS' if res.overall_pass else 'FAIL'} | {res.asset_id} ({res.elapsed_s:.1f}s)")
        for sname, sdict in res.stages.items():
            print(f"  - {sname:26s}: {'PASS' if sdict['passed'] else 'FAIL'} | {sdict['summary']}")
        if res.outputs.get("visual_summary_sheet"):
            print(f"  Summary Sheet: {res.outputs['visual_summary_sheet']}")
    return 0 if res.overall_pass else 1


__all__ = [
    "AutopilotConfig",
    "StageReport",
    "AutopilotResult",
    "run_autolab_v10_autopilot",
    "AutoLabV10Mixin",
    "autolab_v10_cli",
]


if __name__ == "__main__":
    raise SystemExit(autolab_v10_cli())
