#!/usr/bin/env python3
"""
Sprint 02 benchmark: kinematic sweep + anisotropic stress + REAL Bambu CLI slicer check on the six
mech-LEGO primitives + tolerance coupon, plus READ-ONLY audits of the 4 real Drive benchmark props.

Usage:
  python benchmark_kinematic_stress.py                      # full benchmark, prints score
  python benchmark_kinematic_stress.py --record R0 --hypothesis "..." [--pivot]
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
import time
import traceback
from pathlib import Path
from typing import Any, Dict, List

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(REPO / "labs" / "active" / "sprint_supervisor"))
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

import circuit_breaker  # noqa: E402
import kinematic_stress_lab as ksl  # noqa: E402
import mech_lego as ml  # noqa: E402

SPRINT_ID = "sprint_02_kinematic_stress"
STAGING = REPO / "_local_blitz_staging" / SPRINT_ID
DRIVE_MODELS = Path(r"G:\My Drive\!cosplaydad3d\04_MakerWorld_Models")
DRIVE_PROPS = [
    ("MW_500_hinged_ruin", "stl", DRIVE_MODELS / "MW_500_Foldable_Gothic_Two_Storey_Ruin" / "05_Final_STL_Under500k" / "MW_500_foldable_ruin_hinged_walls.stl"),
    ("MW_10_dragon_dagger", "stl", DRIVE_MODELS / "MW_10_Fantasy_Dagger" / "05_Final_STL_Under500k" / "MW10_Dragon_Wing_Fantasy_Dagger_Full_Ergonomic_mm.stl"),
    ("MW_307_pistol", "3mf", DRIVE_MODELS / "MW_307_Miss_Fortune_Broken_Covenant_Prestige_Pistol" / "06_Bambu_3MF_Profile" / "MW_307_Miss_Fortune_Broken_Covenant_Prestige_Pistol.3mf"),
    ("MW_242_dice_tower", "3mf", DRIVE_MODELS / "MW_242_ZeroSupport_Scrollwork_Dice_Tower_And_Tray" / "06_Bambu_3MF_Profile" / "MW_242_ZeroSupport_Scrollwork_Dice_Tower_And_Tray_Plate.3mf"),
]
CODE_FILES = [HERE / "kinematic_stress_lab.py", HERE / "mech_lego.py", HERE / "benchmark_kinematic_stress.py",
              HERE / "test_kinematic_stress_lab.py", HERE / "__init__.py"]


def hb(msg: str) -> None:
    circuit_breaker.heartbeat(STAGING, "benchmark", msg)


def _sha1(p: Path) -> str:
    return hashlib.sha1(p.read_bytes()).hexdigest()


def bambu_check(stl: Path, label: str) -> Dict[str, Any]:
    """Real Bambu Studio CLI zero-floating-region check (cached by exact STL bytes)."""
    from cosplaydad.cad.bambu_slice_qa import audit_stl_bambu_warning

    cache_p = STAGING / "slice_cache.json"
    cache = json.loads(cache_p.read_text(encoding="utf-8")) if cache_p.exists() else {}
    key = _sha1(stl)
    if key in cache:
        return cache[key] | {"cached": True}
    t0 = time.time()
    try:
        w = audit_stl_bambu_warning(stl, label=label, verify_runs=2, timeout=180)
        res = {"ok": w == "", "warning": w}
    except Exception as e:  # pragma: no cover
        res = {"ok": False, "warning": f"EXC {e}"}
    res["elapsed_s"] = round(time.time() - t0, 2)
    res["label"] = label
    if not res["warning"].startswith("EXC") and "SLICER_ERROR" not in res["warning"]:
        cache[key] = res
        cache_p.write_text(json.dumps(cache, indent=1), encoding="utf-8")
    return res


def eval_primitive(prim: ml.MechPrimitive, out_dir: Path, slicer: bool) -> Dict[str, Any]:
    t0 = time.time()
    stl = prim.export_print_stl(out_dir / f"{prim.name}.stl")
    topo = ksl.topology_report(prim.plate(), prim.expected_bodies)
    hb(f"{prim.name}: sweeping")
    sw = ksl.sweep_kinematic_envelope(prim.model, 21, with_witness=True, heartbeat_fn=hb)
    stress = []
    for member, case in prim.stress:
        r = ksl.solve_cantilever_stress(member, case)
        sug = ksl.suggest_reinforcement(member, case, r) if r.get("ok") else {}
        stress.append({k: v for k, v in r.items() if not k.startswith("_") and k != "profile"}
                      | {"profile_head": r.get("profile", [])[:3], "reinforcement": sug})
    comp = [f for f in sw["flex"]] + [s.report() for s in prim.static_compliant]
    pairs = sw["pairs"]
    g_rate = sum(1 for p in pairs if p["band"] == "GOLDILOCKS") / max(1, len(pairs))
    sl = bambu_check(stl, prim.name) if slicer else {"ok": None, "warning": "skipped"}
    return {
        "name": prim.name,
        "stl": str(stl),
        "topology": topo,
        "sweep": {k: v for k, v in sw.items()},
        "goldilocks_rate": g_rate,
        "stress": stress,
        "compliant": comp,
        "bambu": sl,
        "params": prim.params,
        "elapsed_s": round(time.time() - t0, 2),
    }


def run_pytest() -> Dict[str, Any]:
    t0 = time.time()
    proc = subprocess.run([sys.executable, "-m", "pytest", str(HERE), "-q", "-p", "no:cacheprovider"],
                          capture_output=True, text=True, cwd=str(REPO))
    tail = (proc.stdout or "")[-1500:]
    passed = int(m.group(1)) if (m := re.search(r"(\d+) passed", tail)) else 0
    failed = int(m.group(1)) if (m := re.search(r"(\d+) failed", tail)) else 0
    errors = int(m.group(1)) if (m := re.search(r"(\d+) error", tail)) else 0
    return {"passed": passed, "failed": failed, "errors": errors, "rc": proc.returncode,
            "green": proc.returncode == 0 and failed == 0 and errors == 0 and passed > 0,
            "elapsed_s": round(time.time() - t0, 1), "tail": tail[-600:]}


def run_benchmark(tag: str = "dev", slicer: bool = True, drive: bool = True, pytest_run: bool = True) -> Dict[str, Any]:
    out_dir = STAGING / "rounds" / tag
    out_dir.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    prims: Dict[str, Any] = {}
    for name, builder in ml.PRIMITIVE_BUILDERS.items():
        hb(f"build {name}")
        try:
            prims[name] = eval_primitive(builder(), out_dir, slicer)
        except Exception as e:
            prims[name] = {"name": name, "error": f"{type(e).__name__}: {e}", "trace": traceback.format_exc()[-1500:]}
    # coupon
    hb("coupon")
    coupon: Dict[str, Any]
    try:
        cres = ml.build_tolerance_calibration_coupon(out_dir / "tolerance_coupon_P2S.stl")
        cprim = cres.pop("primitive")
        csw = ksl.sweep_kinematic_envelope(cprim.model, 21, with_witness=False, heartbeat_fn=hb)
        coupon = cres | {"sweep_collision_free": csw["collision_free"],
                         "peg_clearances": {p["pair"]: [p["d_min_mm"], p["band"]] for p in csw["pairs"]},
                         "bambu": bambu_check(Path(cres["stl"]), "tolerance_coupon") if slicer else {"ok": None}}
    except Exception as e:
        coupon = {"error": f"{type(e).__name__}: {e}", "trace": traceback.format_exc()[-1500:]}
    # drive props (read-only, cached)
    drive_res: Dict[str, Any] = {}
    if drive:
        for label, kind, path in DRIVE_PROPS:
            hb(f"drive {label}")
            try:
                if not path.exists():
                    drive_res[label] = {"audit_ok": False, "error": "missing on Drive"}
                elif kind == "stl":
                    case = ksl.StressCase(name=f"{label}_swing", tip_load_n=15.0, gravity_g=3.0, auto_clamp=True) if "dagger" in label else None
                    drive_res[label] = ksl.audit_drive_stl(path, STAGING, stress=case)
                else:
                    drive_res[label] = ksl.audit_drive_3mf(path, STAGING, slice_check=slicer)
            except Exception as e:
                drive_res[label] = {"audit_ok": False, "error": f"{type(e).__name__}: {e}", "trace": traceback.format_exc()[-1200:]}

    # ------------------------------- scoring -------------------------------
    ok_prims = [p for p in prims.values() if "error" not in p]
    n6 = len(ml.PRIMITIVE_BUILDERS)
    G = sum(p["goldilocks_rate"] for p in ok_prims) / n6
    bambu_items = [p["bambu"].get("ok") for p in ok_prims] + [coupon.get("bambu", {}).get("ok")]
    B = sum(1 for x in bambu_items if x is True) / (n6 + 1)
    sf_items = [s.get("pass", False) for p in ok_prims for s in p["stress"]]
    n_sf = sum(len(ml.PRIMITIVE_BUILDERS[k]().stress) for k in ml.PRIMITIVE_BUILDERS) if len(ok_prims) < n6 else len(sf_items)
    SFr = sum(1 for x in sf_items if x) / max(1, n_sf)
    comp_items = [c.get("strain_pass", False) for p in ok_prims for c in p["compliant"]]
    C = sum(1 for x in comp_items if x) / max(1, len(comp_items)) if comp_items else 0.0
    D = sum(1 for r in drive_res.values() if r.get("audit_ok")) / len(DRIVE_PROPS) if drive else 0.0
    S = 30 * G + 25 * B + 25 * SFr + 10 * C + 10 * D

    floor_topo = len(ok_prims) == n6 and all(p["topology"]["watertight_pass"] for p in ok_prims) \
        and coupon.get("topology", {}).get("watertight_pass", False)
    floor_coll = len(ok_prims) == n6 and all(p["sweep"]["collision_free"] for p in ok_prims) \
        and coupon.get("sweep_collision_free", False)
    pyt = run_pytest() if pytest_run else {"green": None}
    floor_pass = bool(floor_topo and floor_coll and pyt.get("green") is True)

    worst = []
    for p in ok_prims:
        for pr in p["sweep"]["pairs"]:
            if pr["band"] != "GOLDILOCKS":
                worst.append(f"{p['name']}:{pr['pair']} d={pr['d_min_mm']} {pr['band']}")
        for s in p["stress"]:
            if not s.get("pass"):
                worst.append(f"{p['name']}:{s['case']} SF={s.get('min_sf')}")
        for c in p["compliant"]:
            if not c.get("strain_pass"):
                worst.append(f"{p['name']}:{c.get('name')} strain={c.get('peak_strain_pct')}%")
        if p["bambu"].get("ok") is False:
            worst.append(f"{p['name']}: bambu '{p['bambu'].get('warning', '')[:90]}'")
    for p in prims.values():
        if "error" in p:
            worst.append(f"{p['name']}: ERROR {p['error']}")
    if coupon.get("bambu", {}).get("ok") is False:
        worst.append(f"coupon: bambu '{coupon['bambu'].get('warning', '')[:90]}'")

    summary = {
        "tag": tag,
        "score": round(S, 3),
        "components": {"goldilocks_rate": round(G, 4), "bambu_zero_warning_rate": round(B, 4),
                       "sf_pass_rate": round(SFr, 4), "compliant_strain_score": round(C, 4),
                       "drive_audit_coverage": round(D, 4)},
        "floor": {"topology": bool(floor_topo), "zero_collisions": bool(floor_coll), "pytest": pyt, "floor_pass": floor_pass},
        "issues": worst,
        "primitives": {k: {"topology": v.get("topology", {}).get("signature"),
                           "goldilocks_rate": v.get("goldilocks_rate"),
                           "pairs": [(pr["pair"], pr["d_min_mm"], pr["band"], pr["worst_t"], pr["max_interference_mm3"])
                                     for pr in v.get("sweep", {}).get("pairs", [])],
                           "flex": [(f["name"], f["max_deflection_mm"], f["peak_strain_pct"]) for f in v.get("sweep", {}).get("flex", [])],
                           "stress": [(s["case"], s.get("min_sf"), s.get("governing_mode"), s.get("weakest_neck", {}).get("world_xyz_mm"))
                                      for s in v.get("stress", [])],
                           "bambu": v.get("bambu", {}).get("ok"),
                           "error": v.get("error")} for k, v in prims.items()},
        "coupon": {k: v for k, v in coupon.items() if k not in ("trace",)},
        "drive": {k: {"audit_ok": v.get("audit_ok"), "min_sf": (v.get("stress") or {}).get("min_sf", v.get("min_sf_any")),
                      "bambu_ok": (v.get("bambu_slice") or {}).get("ok"), "error": v.get("error")} for k, v in drive_res.items()},
        "elapsed_s": round(time.time() - t0, 1),
    }
    (out_dir / "benchmark_full.json").write_text(json.dumps({"summary": summary, "primitives": prims, "drive": drive_res},
                                                            indent=1, default=str), encoding="utf-8")
    (out_dir / "benchmark_summary.json").write_text(json.dumps(summary, indent=1, default=str), encoding="utf-8")
    return summary


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--record", default="", help="round id to record via circuit_breaker (e.g. R0)")
    ap.add_argument("--hypothesis", default="")
    ap.add_argument("--notes", default="")
    ap.add_argument("--pivot", action="store_true")
    ap.add_argument("--no-slicer", action="store_true")
    ap.add_argument("--no-drive", action="store_true")
    ap.add_argument("--no-pytest", action="store_true")
    a = ap.parse_args()
    tag = a.record or "dev"
    s = run_benchmark(tag, slicer=not a.no_slicer, drive=not a.no_drive, pytest_run=not a.no_pytest)
    print(json.dumps({k: s[k] for k in ("score", "components", "issues", "elapsed_s")}, indent=1, default=str))
    print("FLOOR:", json.dumps({k: (v if k != "pytest" else {kk: v[kk] for kk in ("passed", "failed", "green")} if isinstance(v, dict) and "passed" in v else v)
                                for k, v in s["floor"].items()}, default=str))
    if a.record:
        err = "" if s["floor"]["floor_pass"] else "FLOOR_FAIL:" + ";".join(i.split(" ")[0] for i in s["issues"][:3])
        res = circuit_breaker.record_round(
            STAGING, a.record, s["score"], s["floor"]["floor_pass"],
            floor_details={k: (v if k != "pytest" else {kk: v.get(kk) for kk in ("passed", "failed", "errors", "green")})
                           for k, v in s["floor"].items()},
            metrics=s["components"] | {"issues": s["issues"][:12]}, error_sig=err, is_pivot=a.pivot,
            hypothesis=a.hypothesis, notes=a.notes, champion_files=[str(p) for p in CODE_FILES if p.exists()])
        print("VERDICT:", json.dumps(res["evaluation"], indent=1, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
