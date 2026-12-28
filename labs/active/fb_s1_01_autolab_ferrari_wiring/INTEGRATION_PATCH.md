# Wave-B Integration Patch Spec (`fb_s1_07_integrate`)

> **Target:** Promote `ferrari_domain_verifiers.py` and `autolab_ferrari_bridge.py` from
> `labs/active/fb_s1_01_autolab_ferrari_wiring/` into `cosplaydad/labs/autolab/` with
> **zero** breaking changes to existing `AutoLabSession` signatures, `pytest tests/test_autolab_*.py`,
> or PEP-562 cold-import latency (`< 95 ms`).

---

## 1. Module Placement

Move (and update internal import from `ferrari_domain_verifiers` -> `cosplaydad.labs.autolab.ferrari_verifiers`):

| Sandbox Champion File | Canonical Production Module |
| :--- | :--- |
| `ferrari_domain_verifiers.py` | `cosplaydad/labs/autolab/ferrari_verifiers.py` |
| `autolab_ferrari_bridge.py` | `cosplaydad/labs/autolab/ferrari_bridge.py` |
| `test_autolab_ferrari_wiring.py` | `tests/test_autolab_ferrari_wiring.py` |

---

## 2. Hook 1 — `cosplaydad/labs/autolab/session.py` (~18 lines)

1. Inherit `AutoLabFerrariMixin` lazily (or delegate `.evaluate_round_ferrari` & `.build_and_verify_kit` directly inside `AutoLabSession` so `session.py` keeps zero new top-level heavy imports):

```python
# In `_round_qa_gate(round_metrics)` (lines ~62-75):
    ferrari = round_metrics.get("ferrari")
    if isinstance(ferrari, dict) and ferrari.get("strict_gate", True) and not ferrari.get("qa_pass", False):
        qa["qa_pass"] = False
        qa["ferrari_qa_pass"] = False
        qa["ferrari_failures"] = list(ferrari.get("failures") or [])
    return qa
```

2. Add two opt-in methods on `AutoLabSession` (leaving `evaluate_round(...)` signature 100% untouched!):

```python
    def evaluate_round_ferrari(
        self,
        round_id: str,
        stl_path: Path,
        *,
        bed_stl_path: Optional[Path] = None,
        ferrari_cfg: Optional[Any] = None,
        ferrari_target: Optional[Any] = None,
        skip_base_cv: bool = False,
        **evaluate_round_kwargs: Any,
    ) -> Dict[str, Any]:
        from cosplaydad.labs.autolab.ferrari_bridge import evaluate_round_ferrari as _eval_ferrari

        return _eval_ferrari(
            self,
            round_id,
            stl_path,
            bed_stl_path=bed_stl_path,
            ferrari_cfg=ferrari_cfg,
            ferrari_target=ferrari_target,
            skip_base_cv=skip_base_cv,
            **evaluate_round_kwargs,
        )

    def build_and_verify_kit(
        self,
        stl_path: Optional[Path] = None,
        out_dir: Optional[Path] = None,
        **kwargs: Any,
    ) -> Dict[str, Any]:
        from cosplaydad.labs.autolab.ferrari_bridge import build_and_verify_kit as _build_kit

        champ = self.get_champion() if stl_path is None else None
        src = Path(stl_path) if stl_path is not None else Path((champ or {})["champion_stl"])
        return _build_kit(
            src,
            Path(out_dir) if out_dir is not None else (self.root / "04_Print_Kits"),
            name=self.asset_id,
            domain=self.domain,
            **kwargs,
        )
```

---

## 3. Hook 2 — `cosplaydad/labs/autolab/pipelines.py` (~12 lines)

Expose a single opt-in `verify_pipeline_output(...)` helper at the bottom of `pipelines.py` so any pipeline (`build_weapon_from_concept`, `build_terrain_from_concept`, `build_photoframe_from_concept`, `build_organic_from_concept`) can optionally attach a `"ferrari"` key when `run_ferrari=True`:

```python
def verify_pipeline_output(
    out_stl: Path,
    domain: str,
    *,
    run_slicer: bool = True,
    slicer_timeout_s: int = 120,
    extra: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    from cosplaydad.labs.autolab.ferrari_verifiers import get_default_registry

    return get_default_registry().verify(
        domain, out_stl, run_slicer=run_slicer, slicer_timeout_s=slicer_timeout_s, extra=extra
    ).to_dict()
```

---

## 4. Hook 3 — `cosplaydad/labs/autolab/cli.py` (~18 lines)

Add subcommand `cd3d autolab verify-ferrari <stl_or_3mf> --domain ...`:

```python
def _cmd_verify_ferrari(args: argparse.Namespace) -> int:
    from cosplaydad.labs.autolab.ferrari_bridge import verify_ferrari_cli

    argv = [str(args.target), "--domain", str(args.domain), "--timeout", str(args.timeout),
            "--size", str(args.size), "--bed", str(args.bed), "--target-sf", str(args.target_sf)]
    if args.no_slicer:
        argv.append("--no-slicer")
    if args.check_maker_mark:
        argv.append("--check-maker-mark")
    if args.out:
        argv.extend(["--out", str(args.out)])
    if args.json:
        argv.append("--json")
    return verify_ferrari_cli(argv)
```

And in `main()`:

```python
    p_vf = sub.add_parser("verify-ferrari", help="Run Wave-1 CAD Ferrari domain + Bambu slicer-in-the-loop verification")
    p_vf.add_argument("target", help="Path to .stl or .3mf file")
    p_vf.add_argument("--domain", default="weapon", choices=("weapon", "terrain", "mechanism", "wearable", "mechatronics", "surface_craft"))
    p_vf.add_argument("--no-slicer", action="store_true")
    p_vf.add_argument("--timeout", type=int, default=120)
    p_vf.add_argument("--size", default="M", choices=("S", "M", "L", "XL"))
    p_vf.add_argument("--bed", default="standard", choices=("a1_mini", "standard", "large"))
    p_vf.add_argument("--target-sf", type=float, default=2.5)
    p_vf.add_argument("--check-maker-mark", action="store_true")
    p_vf.add_argument("--out", default=None)
    p_vf.add_argument("--json", action="store_true")
    p_vf.set_defaults(func=_cmd_verify_ferrari)
```

---

## 5. Hook 4 — `cosplaydad/labs/autolab/__init__.py` (~12 lines)

Register lazy PEP-562 exports in `_SUBMODULES` and `_SYMBOL_TO_MODULE` (preserves sub-50 ms cold import!):

```python
# Add to _SUBMODULES:
"ferrari_bridge", "ferrari_verifiers",

# Add to _SYMBOL_TO_MODULE:
"DomainSuiteResult": "cosplaydad.labs.autolab.ferrari_verifiers",
"DomainVerifierRegistry": "cosplaydad.labs.autolab.ferrari_verifiers",
"SessionFerrariConfig": "cosplaydad.labs.autolab.ferrari_bridge",
"VerifierResult": "cosplaydad.labs.autolab.ferrari_verifiers",
"build_and_verify_kit": "cosplaydad.labs.autolab.ferrari_bridge",
"evaluate_round_ferrari": "cosplaydad.labs.autolab.ferrari_bridge",
"ferrari_round_qa_gate": "cosplaydad.labs.autolab.ferrari_bridge",
"get_default_registry": "cosplaydad.labs.autolab.ferrari_verifiers",
"verify_mechatronics_conduit": "cosplaydad.labs.autolab.ferrari_verifiers",
"verify_mechanism_kinematics": "cosplaydad.labs.autolab.ferrari_verifiers",
"verify_printcraft_slicer": "cosplaydad.labs.autolab.ferrari_verifiers",
"verify_surface_and_inlay": "cosplaydad.labs.autolab.ferrari_verifiers",
"verify_wearable_ergo": "cosplaydad.labs.autolab.ferrari_verifiers",
```

---

## 6. Upstream Empirical Finding for Wave-B (Optional `gcode_telemetry.py` Polish)

During R0/R1 benchmarking against dense `tree(auto)` supports (`MW10` dagger, `MW_304B` mask),
Bambu Studio's exported G-code emitted thousands of `G1 E+...` deretractions inside `; FEATURE: Support`
blocks, causing `gcode_telemetry.parse_gcode()` to inflate raw `support_g` vs `result.json`'s exact
`filament_g` delta (`supported_filament_g - zero_support_filament_g`).
`ferrari_domain_verifiers.verify_printcraft_slicer` already compensates by computing Bambu-authoritative
`net_support_g` / `net_support_pct` alongside `raw_gcode_support_pct`. In Wave-B, `gcode_telemetry.parse_gcode()`
can optionally track net retraction balance (`ret_debt`) per feature to eliminate deretraction double-counting at the source.

