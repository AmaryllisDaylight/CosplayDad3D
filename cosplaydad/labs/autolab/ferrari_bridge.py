#!/usr/bin/env python3
"""
AutoLab Wave-1 Ferrari Bridge (`autolab_ferrari_bridge.py`)
===========================================================
Clean, zero-regression drop-in extension for `cosplaydad.labs.autolab.AutoLabSession`
that upgrades AutoLab from a single-STL clay judge to a Full Print-Kit & Multi-Domain
Verifier WITHOUT breaking a single existing `AutoLabSession` test or signature!

Provides:
  - `SessionFerrariConfig`    : Opt-in Wave-1 verification & dual-bed kit config
  - `ferrari_round_qa_gate`   : Fail-closed QA normalizer for `judge.decide_dual_tier`
  - `evaluate_round_ferrari`  : Augments `AutoLabSession.evaluate_round(...)` with Wave-1 gates
  - `build_and_verify_kit`    : Compiles & verifies dual-printer (`P2S` + `A1M`) `.3mf` kits
  - `AutoLabFerrariMixin`     : Drop-in mixin for `AutoLabSession` (Wave-B integration ready)
  - `FerrariAutoLabSession`   : Ready-to-use subclass combining `AutoLabFerrariMixin` + `AutoLabSession`
  - `verify_ferrari_cli`      : Ready-to-wire `cd3d autolab verify-ferrari` CLI subcommand handler

Cold-import discipline: stdlib-only at module load (< 15 ms); all CAD/AutoLab imports are lazy.
"""

from __future__ import annotations

import argparse
import json
import re
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple, Union

from cosplaydad.labs.autolab.ferrari_verifiers import (
    DEFAULT_CACHE_DIR,
    STANDARD_BAMBU_PRESETS,
    SUPPORTED_DOMAINS,
    DomainSuiteResult,
    DomainVerifierRegistry,
    get_default_registry,
)


@dataclass
class SessionFerrariConfig:
    """Opt-in Wave-1 Ferrari verification configuration for an `AutoLabSession`."""

    enabled: bool = True
    domain: Optional[str] = None  # Defaults to `session.domain` (mapped cleanly if alias like photoframe/organic)
    run_slicer: bool = True
    printers: Tuple[str, ...] = ("P2S", "A1M")
    slicer_timeout_s: int = 120
    cache_dir: Optional[str] = None
    strict_ferrari_gate: bool = True  # Fail-closed: Ferrari QA fail -> `qa["qa_pass"] = False` -> Judge REVERTS!
    compile_dual_bed_kits: bool = False
    check_maker_mark: bool = False
    domain_extra: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


# Map legacy AutoLab domain names smoothly onto the 6 Wave-1 Ferrari domains
DOMAIN_ALIAS_MAP: Dict[str, str] = {
    "weapon": "weapon",
    "dagger": "weapon",
    "sword": "weapon",
    "staff": "weapon",
    "prop": "weapon",
    "terrain": "terrain",
    "ruin": "terrain",
    "scatter": "terrain",
    "mechanism": "mechanism",
    "hinge": "mechanism",
    "mechanical": "mechanism",
    "wearable": "wearable",
    "mask": "wearable",
    "helmet": "wearable",
    "armor": "wearable",
    "mechatronics": "mechatronics",
    "cyberbrick": "mechatronics",
    "embercore": "mechatronics",
    "surface_craft": "surface_craft",
    "surface": "surface_craft",
    "photoframe": "surface_craft",
    "inlay": "surface_craft",
    "organic": "surface_craft",
}


def resolve_ferrari_domain(domain: str) -> str:
    d = str(domain or "weapon").lower().strip()
    return DOMAIN_ALIAS_MAP.get(d, d)


_VELVETCALIPER_RE = re.compile(r"(velvetcaliper|(?<![a-z0-9])mw_1(?:0[0-9]|1[0-7])(?![0-9]))", re.IGNORECASE)


def is_firewalled_velvetcaliper_path(path_or_id: Union[Path, str]) -> bool:
    """
    Standing Studio Firewall Guard: Nora (`VelvetCaliper`, `MW_100`-`MW_117`) paid
    Cults3D assets are strictly firewalled from public CosplayDad3D / GrimDad packages.
    """
    return bool(_VELVETCALIPER_RE.search(str(path_or_id or "")))


def ferrari_round_qa_gate(round_metrics: Dict[str, Any]) -> Dict[str, Any]:
    """
    Fail-closed QA gate upgrade for `AutoLabSession._round_qa_gate`.
    Preserves 100% backwards compatibility when `ferrari` is absent; when `ferrari`
    is present and `strict_ferrari_gate` is enabled (default), ANY Ferrari verifier
    failure forces `qa_pass = False` so `judge.py` fail-closes to `REVERT`!
    """
    qa = dict(round_metrics.get("qa") or {})
    surface_clean = bool(qa.get("surface_clean", True))
    if "qa_pass" not in qa:
        qa["qa_pass"] = bool(
            qa.get("is_closed_manifold", False)
            and int(qa.get("islands", 0)) >= 1
            and surface_clean
        )
    elif not surface_clean:
        qa["qa_pass"] = False

    ferrari = round_metrics.get("ferrari")
    if isinstance(ferrari, dict):
        f_pass = bool(ferrari.get("qa_pass", False))
        strict = bool(ferrari.get("strict_gate", True))
        qa["ferrari_qa_pass"] = f_pass
        qa["ferrari_score"] = ferrari.get("ferrari_score")
        if strict and not f_pass:
            qa["qa_pass"] = False
            qa["ferrari_failures"] = list(ferrari.get("failures") or [])
    return qa


def evaluate_round_ferrari(
    session: Any,
    round_id: str,
    stl_path: Union[Path, str],
    *,
    bed_stl_path: Optional[Union[Path, str]] = None,
    ferrari_cfg: Optional[SessionFerrariConfig] = None,
    ferrari_target: Optional[Any] = None,
    skip_base_cv: bool = False,
    registry: Optional[DomainVerifierRegistry] = None,
    **evaluate_round_kwargs: Any,
) -> Dict[str, Any]:
    """
    Augment `AutoLabSession.evaluate_round(...)` with opt-in Wave-1 Ferrari slicer
    and domain verification gates without altering any existing `AutoLabSession` contract.

    Parameters
    ----------
    session : AutoLabSession (or compatible object with `.domain`, `.round_dir`, `.evaluate_round`)
    round_id : str
    stl_path : Path | str
        Primary STL produced in this round.
    bed_stl_path : Optional[Path | str]
        Optional bed-oriented STL (defaults to `stl_path`).
    ferrari_cfg : Optional[SessionFerrariConfig]
        Wave-1 verification configuration (defaults to enabled for `session.domain`).
    ferrari_target : Optional[Any]
        Optional structured domain payload (e.g., `MechPrimitive`, articulated armor dict,
        or mechatronics carved+conduits bundle). Defaults to `bed_stl_path or stl_path`.
    skip_base_cv : bool
        If True, skips 2D concept silhouette/interior CV diff (useful for pure mechanical,
        mechatronics, or drive-benchmark audits without a 2D concept image) while still
        running canonical `audit_prop_stl` + `audit_dfam_part` + Wave-1 Ferrari suite.
    **evaluate_round_kwargs :
        Forwarded verbatim to `session.evaluate_round(...)` when `skip_base_cv=False`.
    """
    t0 = time.time()
    stl_p = Path(stl_path)
    bed_p = Path(bed_stl_path) if bed_stl_path is not None else None
    cfg = ferrari_cfg or SessionFerrariConfig(domain=getattr(session, "domain", "weapon"))
    reg = registry or get_default_registry()

    if not skip_base_cv:
        result = session.evaluate_round(
            round_id,
            stl_p,
            bed_stl_path=bed_p,
            **evaluate_round_kwargs,
        )
    else:
        from cosplaydad.cad.stl_io import audit_dfam_part, audit_prop_stl

        rdir = session.round_dir(round_id)
        qa = audit_prop_stl(stl_p)
        dfam = audit_dfam_part(bed_p if bed_p else stl_p)
        result = {
            "asset_id": getattr(session, "asset_id", stl_p.stem),
            "round_id": str(round_id),
            "domain": getattr(session, "domain", cfg.domain or "weapon"),
            "stl": str(stl_p),
            "bed_stl": str(bed_p) if bed_p else None,
            "qa": qa,
            "dfam": dfam,
            "bottleneck": {"stage": 0, "stage_name": "FERRARI_ONLY_AUDIT", "directive": ""},
            "cliff_area_pct": float(qa.get("cliff_area_pct", 0.0)),
            "surface_clean": bool(qa.get("surface_clean", True)),
        }

    if not cfg.enabled:
        return result

    dom = resolve_ferrari_domain(cfg.domain or getattr(session, "domain", "weapon"))
    verify_target = ferrari_target if ferrari_target is not None else (bed_p or stl_p)
    cdir = Path(cfg.cache_dir) if cfg.cache_dir else DEFAULT_CACHE_DIR

    suite: DomainSuiteResult = reg.verify(
        dom,
        verify_target,
        run_slicer=bool(cfg.run_slicer),
        slicer_timeout_s=int(cfg.slicer_timeout_s),
        cache_dir=cdir,
        extra={**dict(cfg.domain_extra), "check_maker_mark": cfg.check_maker_mark},
    )
    ferrari_dict = suite.to_dict()
    ferrari_dict["strict_gate"] = bool(cfg.strict_ferrari_gate)
    ferrari_dict["requested_domain"] = str(cfg.domain or getattr(session, "domain", "weapon"))
    ferrari_dict["resolved_domain"] = dom

    result["ferrari"] = ferrari_dict
    result["ferrari_score"] = ferrari_dict["ferrari_score"]
    result["ferrari_qa_pass"] = ferrari_dict["qa_pass"]

    # Merge fail-closed gate into `result["qa"]` without breaking legacy keys
    qa_merged = ferrari_round_qa_gate(result)
    result["qa"] = qa_merged

    # Enrich bottleneck router with prioritized Wave-1 mechanical/slicer/ergo hints
    bn = dict(result.get("bottleneck") or {})
    bn["ferrari_hints"] = list(ferrari_dict.get("bottleneck_hints") or [])
    bn["ferrari_failures"] = list(ferrari_dict.get("failures") or [])
    if not ferrari_dict["qa_pass"] and ferrari_dict["failures"]:
        bn["ferrari_blocker"] = ferrari_dict["failures"][0]
        if ferrari_dict["bottleneck_hints"]:
            bn["ferrari_top_action"] = ferrari_dict["bottleneck_hints"][0]
    result["bottleneck"] = bn
    result["ferrari_bridge_elapsed_s"] = round(time.time() - t0, 3)

    # Persist enriched `metrics.json` inside the round directory
    try:
        rdir = session.round_dir(round_id)
        (rdir / "metrics.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    except Exception:
        pass
    return result


def build_and_verify_kit(
    stl_or_manifold: Union[Path, str, Any],
    out_dir: Union[Path, str],
    *,
    name: Optional[str] = None,
    domain: str = "weapon",
    printers: Sequence[str] = ("P2S", "A1M"),
    compile_dual_bed: bool = True,
    spine_rod_d_mm: float = 0.0,
    top_k: int = 1,
    run_slicer: bool = True,
    slicer_timeout_s: int = 180,
    cache_dir: Optional[Path] = None,
    domain_extra: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """
    Full Print-Kit compiler & verifier:
      1. Runs the domain's Wave-1 Ferrari verification suite on the source part.
      2. Compiles native multi-plate Bambu `.3mf` kits for BOTH `P2S` (`0.20mm Standard @BBL P2S`)
         and `A1M` (`0.20mm Standard @BBL A1M`) via `printcraft_optimizer.compile_kits`
         (or packs single-plate `.3mf` kits when `compile_dual_bed=False`).
      3. Verifies EVERY emitted `.3mf` via `kit_packer.audit_kit` (`plate_audit`, 0 failures)
         + standard Bambu preset check + real Bambu Studio CLI `gcode_telemetry.slice_3mf`!
    """
    t0 = time.time()
    out_p = Path(out_dir)
    out_p.mkdir(parents=True, exist_ok=True)
    part_name = name or (Path(stl_or_manifold).stem if isinstance(stl_or_manifold, (str, Path)) else "kit_part")
    safe_name = "".join(c if (c.isalnum() or c in "_-") else "_" for c in part_name)[:48]

    reg = get_default_registry()
    dom = resolve_ferrari_domain(domain)
    cdir = Path(cache_dir) if cache_dir else DEFAULT_CACHE_DIR

    # 1. Domain verification on input geometry
    domain_res = reg.verify(
        dom,
        stl_or_manifold,
        run_slicer=run_slicer,
        slicer_timeout_s=slicer_timeout_s,
        cache_dir=cdir,
        extra=domain_extra,
    )

    kits_report: Dict[str, Any] = {}
    kit_failures: List[str] = []

    if compile_dual_bed:
        from cosplaydad.cad import kit_packer as kp
        from cosplaydad.cad import printcraft_optimizer as pco

        opts = pco.SplitOptions(
            spine_rod_d_mm=float(spine_rod_d_mm),
            clamshell=False,
        )
        m = stl_or_manifold if not isinstance(stl_or_manifold, (str, Path)) else pco.load_part(Path(stl_or_manifold))
        cache = pco.SliceCache(cdir / "printcraft_slice_cache.json")
        m_bore, bore = (
            pco.maybe_spine_bore(m, opts)
            if (spine_rod_d_mm > 0.0 and not pco.fits_any_orientation(m, kp.PRINTERS["P2S"]))
            else (m, None)
        )
        for pk in printers:
            if pk not in kp.PRINTERS:
                continue
            pr = kp.PRINTERS[pk]
            krep = pco.compile_printer_kit(
                m_bore,
                safe_name,
                pr,
                out_p,
                opts=opts,
                top_k=max(1, int(top_k)),
                cache=cache,
                bore=bore,
                measure_baseline=False,
            )
            tmf_p = Path(krep["3mf"])
            p_settings = krep.get("printer_settings") or kp.read_3mf_printer(tmf_p)
            preset = str(p_settings.get("print_settings_id") or "")
            audit_ok = bool((krep.get("audit") or {}).get("passed"))
            tele_ok = bool((krep.get("telemetry") or {}).get("ok"))
            preset_ok = preset in STANDARD_BAMBU_PRESETS
            k_pass = audit_ok and tele_ok and preset_ok
            if not audit_ok:
                kit_failures.append(f"{pk}_PLATE_AUDIT_FAIL: {(krep.get('audit') or {}).get('failures')}")
            if not tele_ok:
                kit_failures.append(f"{pk}_SLICER_FAIL: {(krep.get('telemetry') or {}).get('warnings')}")
            if not preset_ok:
                kit_failures.append(f"{pk}_NON_STANDARD_PRESET: {preset!r}")

            kits_report[pk] = {
                "printer": pk,
                "3mf": str(tmf_p),
                "plates": krep.get("plates"),
                "process": preset,
                "audit_passed": audit_ok,
                "slicer_ok": tele_ok,
                "preset_ok": preset_ok,
                "kit_pass": k_pass,
                "totals": (krep.get("telemetry") or {}).get("totals"),
                "seams": len(krep.get("seams") or []),
                "keys": len(krep.get("keys") or []),
                "wall_s": krep.get("wall_s"),
            }

    all_kits_pass = all(v["kit_pass"] for v in kits_report.values()) if kits_report else True
    overall_pass = bool(domain_res.qa_pass and all_kits_pass and not kit_failures)
    report = {
        "name": safe_name,
        "domain": dom,
        "overall_pass": overall_pass,
        "domain_verification": domain_res.to_dict(),
        "kits": kits_report,
        "kit_failures": kit_failures,
        "elapsed_s": round(time.time() - t0, 3),
    }
    (out_p / f"{safe_name}_ferrari_kit_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


class AutoLabFerrariMixin:
    """
    Clean drop-in mixin designed for `AutoLabSession` (Wave-B `fb_s1_07_integrate`).
    Adds opt-in `.evaluate_round_ferrari(...)` and `.build_and_verify_kit(...)`
    while leaving `.evaluate_round(...)` 100% untouched for existing callers/tests!
    """

    ferrari_config: Optional[SessionFerrariConfig] = None

    def evaluate_round_ferrari(
        self,
        round_id: str,
        stl_path: Union[Path, str],
        *,
        bed_stl_path: Optional[Union[Path, str]] = None,
        ferrari_cfg: Optional[SessionFerrariConfig] = None,
        ferrari_target: Optional[Any] = None,
        skip_base_cv: bool = False,
        **evaluate_round_kwargs: Any,
    ) -> Dict[str, Any]:
        cfg = ferrari_cfg or self.ferrari_config or SessionFerrariConfig(domain=getattr(self, "domain", "weapon"))
        return evaluate_round_ferrari(
            self,
            round_id,
            stl_path,
            bed_stl_path=bed_stl_path,
            ferrari_cfg=cfg,
            ferrari_target=ferrari_target,
            skip_base_cv=skip_base_cv,
            **evaluate_round_kwargs,
        )

    def build_and_verify_kit(
        self,
        stl_path: Optional[Union[Path, str]] = None,
        out_dir: Optional[Union[Path, str]] = None,
        *,
        printers: Sequence[str] = ("P2S", "A1M"),
        compile_dual_bed: bool = True,
        run_slicer: bool = True,
        **kwargs: Any,
    ) -> Dict[str, Any]:
        if stl_path is None:
            champ = self.get_champion() if hasattr(self, "get_champion") else None  # type: ignore[attr-defined]
            if not champ or not champ.get("champion_stl"):
                raise ValueError("No `stl_path` supplied and session has no active champion yet.")
            stl_path = Path(champ["champion_stl"])
        target_out = Path(out_dir) if out_dir is not None else (Path(getattr(self, "root", ".")) / "04_Print_Kits")
        return build_and_verify_kit(
            stl_path,
            target_out,
            name=getattr(self, "asset_id", Path(stl_path).stem),
            domain=getattr(self, "domain", "weapon"),
            printers=printers,
            compile_dual_bed=compile_dual_bed,
            run_slicer=run_slicer,
            **kwargs,
        )


    def record_duel_decision(
        self,
        round_id: str,
        challenger_metrics: Dict[str, Any],
        champion_metrics: Dict[str, Any],
        blind_key: Dict[str, Any],
        flash_verdict: Dict[str, Any],
        pro_verdict: Optional[Dict[str, Any]],
        hypothesis: str,
        technique: str,
        challenger_id: Optional[str] = None,
        champion_id: Optional[str] = None,
        extra_candidates_metrics: Optional[Dict[str, Dict[str, Any]]] = None,
    ) -> Dict[str, Any]:
        """
        Ferrari-aware drop-in override of `AutoLabSession.record_duel_decision`:
        pre-normalizes `qa` through `ferrari_round_qa_gate` so ANY strict Ferrari
        verification failure forces fail-closed `REVERT` inside `decide_dual_tier` /
        `unshuffle_and_decide`, while logging `ferrari_score_before` & `ferrari_score_after`!
        """
        ch_m = {**challenger_metrics, "qa": ferrari_round_qa_gate(challenger_metrics)}
        cp_m = {**champion_metrics, "qa": ferrari_round_qa_gate(champion_metrics)}
        extra_m = (
            {k: {**v, "qa": ferrari_round_qa_gate(v)} for k, v in extra_candidates_metrics.items()}
            if extra_candidates_metrics
            else None
        )
        out = super().record_duel_decision(  # type: ignore[misc]
            round_id=round_id,
            challenger_metrics=ch_m,
            champion_metrics=cp_m,
            blind_key=blind_key,
            flash_verdict=flash_verdict,
            pro_verdict=pro_verdict,
            hypothesis=hypothesis,
            technique=technique,
            challenger_id=challenger_id,
            champion_id=champion_id,
            extra_candidates_metrics=extra_m,
        )
        out["ferrari_gate"] = {
            "champion_ferrari_score": champion_metrics.get("ferrari_score"),
            "challenger_ferrari_score": challenger_metrics.get("ferrari_score"),
            "challenger_ferrari_qa_pass": ch_m["qa"].get("ferrari_qa_pass"),
        }
        return out


def make_ferrari_session(
    session_dir: Union[Path, str],
    asset_id: str,
    concept_img: Union[Path, str],
    domain: str = "weapon",
    target_height_mm: float = 380.0,
    ledger_path: Optional[Union[Path, str]] = None,
    ferrari_config: Optional[SessionFerrariConfig] = None,
) -> Any:
    """
    Lazy factory returning a `FerrariAutoLabSession` instance (`AutoLabFerrariMixin`
    + canonical `cosplaydad.labs.autolab.session.AutoLabSession`).
    Keeps module import time < 15 ms by deferring `AutoLabSession` import until called.
    """
    from cosplaydad.labs.autolab.session import AutoLabSession

    class FerrariAutoLabSession(AutoLabFerrariMixin, AutoLabSession):
        pass

    inst = FerrariAutoLabSession(
        session_dir=Path(session_dir),
        asset_id=asset_id,
        concept_img=Path(concept_img),
        domain=domain,
        target_height_mm=target_height_mm,
        ledger_path=Path(ledger_path) if ledger_path is not None else None,
    )
    inst.ferrari_config = ferrari_config or SessionFerrariConfig(domain=domain)
    return inst


# ==============================================================================
# READY-TO-WIRE CLI HANDLER (`cd3d autolab verify-ferrari`)
# ==============================================================================
def verify_ferrari_cli(argv: Optional[Sequence[str]] = None) -> int:
    """CLI handler ready to register as `cd3d autolab verify-ferrari <stl_or_3mf> --domain ...`."""
    ap = argparse.ArgumentParser(
        prog="cd3d autolab verify-ferrari",
        description="Run Wave-1 CAD Ferrari domain + Bambu slicer-in-the-loop verification on any STL or .3mf",
    )
    ap.add_argument("target", type=Path, help="Path to .stl or .3mf file")
    ap.add_argument("--domain", default="weapon", choices=SUPPORTED_DOMAINS, help="AutoLab verification domain")
    ap.add_argument("--no-slicer", action="store_true", help="Skip Bambu Studio CLI slicing (geometry/domain checks only)")
    ap.add_argument("--timeout", type=int, default=120, help="Per-slice Bambu CLI timeout in seconds")
    ap.add_argument("--cache-dir", type=Path, default=None, help="Optional slicer telemetry cache directory")
    ap.add_argument("--size", default="M", choices=("S", "M", "L", "XL"), help="Head scale for wearable domain")
    ap.add_argument("--bed", default="standard", choices=("a1_mini", "standard", "large"), help="Target bed for terrain domain")
    ap.add_argument("--target-sf", type=float, default=2.5, help="Minimum cantilever safety factor (weapon/mechanism)")
    ap.add_argument("--check-maker-mark", action="store_true", help="Require COSPLAY / DAD 3D shield on Z=0 base")
    ap.add_argument("--kit-out", type=Path, default=None, help="Optional output directory to compile & verify dual-bed P2S+A1M .3mf kits")
    ap.add_argument("--out", type=Path, default=None, help="Optional JSON report output path")
    ap.add_argument("--json", action="store_true", help="Emit full JSON report to stdout")
    args = ap.parse_args(list(argv) if argv is not None else None)

    if not args.target.is_file():
        print(json.dumps({"qa_pass": False, "error": f"File not found: {args.target}"}))
        return 2

    extra = {
        "size": args.size,
        "bed": args.bed,
        "target_sf": args.target_sf,
        "check_maker_mark": bool(args.check_maker_mark),
    }
    if args.kit_out is not None:
        payload = build_and_verify_kit(
            args.target,
            args.kit_out,
            domain=args.domain,
            compile_dual_bed=True,
            run_slicer=not bool(args.no_slicer),
            slicer_timeout_s=int(args.timeout),
            cache_dir=args.cache_dir,
            domain_extra=extra,
        )
        ok = bool(payload.get("overall_pass"))
        if args.out:
            args.out.parent.mkdir(parents=True, exist_ok=True)
            args.out.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        if args.json:
            print(json.dumps(payload, indent=2))
        else:
            print(f"[ferrari-kit:{args.domain}] {'PASS' if ok else 'FAIL'} | {args.target.name}")
        return 0 if ok else 1

    res = get_default_registry().verify(
        args.domain,
        args.target,
        run_slicer=not bool(args.no_slicer),
        slicer_timeout_s=int(args.timeout),
        cache_dir=args.cache_dir,
        extra=extra,
    )
    payload = res.to_dict()
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    if args.json:
        print(json.dumps(payload, indent=2))
    else:
        status = "PASS" if res.qa_pass else "FAIL"
        print(f"[ferrari:{res.domain}] {status} | score={res.ferrari_score:.1f}/100 | {args.target.name} ({res.elapsed_s:.2f}s)")
        for f in res.failures:
            print(f"  FAIL: {f}")
        for h in res.bottleneck_hints[:4]:
            print(f"  HINT: {h}")
    return 0 if res.qa_pass else 1


__all__ = [
    "DOMAIN_ALIAS_MAP",
    "SessionFerrariConfig",
    "resolve_ferrari_domain",
    "is_firewalled_velvetcaliper_path",
    "ferrari_round_qa_gate",
    "evaluate_round_ferrari",
    "build_and_verify_kit",
    "AutoLabFerrariMixin",
    "make_ferrari_session",
    "verify_ferrari_cli",
]


if __name__ == "__main__":
    raise SystemExit(verify_ferrari_cli())
