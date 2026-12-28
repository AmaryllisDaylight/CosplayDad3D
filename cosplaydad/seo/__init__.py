"""
@CosplayDad3D + GrimDad Unified SEO SDK (`cosplaydad.seo`)
==========================================================
Promoted from the 6-Sprint Autonomous SEO Building Sprint (`2026-12-28`):
  - `mw_seo_engine` & `seo_audit_plugin` : MakerWorld search-first 50-char title & 10-tag scorer + `cd3d audit --v2` plugin
  - `pwa_seo_compiler` & `pwa_seo_validator`: `cosplaydad3d.web.app` static SSR HTML, `robots.txt`, `sitemap.xml` & JSON-LD compiler
  - `links_hub_seo`                      : Deterministic 8-Collection Bio Link Hub (`links.html`) classifier, SEO renderer & GSC kit
  - `catalog_seo_rescuer`                : Read-only 65-model MakerWorld SEO audit, Winner Protection Shield & Cooper Top-15 Rescue exporter
  - `pinterest_pin_factory` & `social_seo_copygen`: 1000x1500 Pinterest visual-search pin factory, bulk CSV & Reddit Google-SEO playbook
  - `seo_telemetry`                      : 17-bucket cookieless search-traffic attribution, UTM builder & 1-click GSC CSV/ZIP importer

CLI entrypoint: `cd3d seo <score|build-pwa|links-hub|rescue-report|pins|telemetry> [args...]`
"""

from __future__ import annotations

import json
import runpy
import sys
from pathlib import Path
from typing import Optional, Sequence


def _delegate(mod_name: str, extra: Sequence[str]) -> int:
    saved = sys.argv[:]
    try:
        sys.argv = [mod_name, *extra]
        runpy.run_module(mod_name, run_name="__main__")
        return 0
    except SystemExit as exc:
        return int(exc.code) if isinstance(exc.code, int) else 0
    finally:
        sys.argv = saved


def cli_main(argv: Optional[Sequence[str]] = None) -> int:
    raw = list(sys.argv[1:] if argv is None else argv)
    if not raw or raw[0] in ("-h", "--help"):
        print(
            "Usage: cd3d seo <subcommand> [args...]\n\n"
            "Subcommands:\n"
            "  score          Score/lint MakerWorld title, 10 tags & listing SEO (mw_seo_engine)\n"
            "  build-pwa      Compile static SSR HTML, robots.txt, sitemap.xml & JSON-LD for pwa_public/\n"
            "  links-hub      Rebuild categorized 8-Collection SEO links.html & GSC checklist\n"
            "  rescue-report  Run read-only 65-model MakerWorld audit & Top-15 Cooper rescue exporter\n"
            "  pins           Generate 1000x1500 Pinterest pins, bulk CSV & Reddit Google-SEO playbook\n"
            "  telemetry      Run search-traffic attribution, UTM builder & GSC CSV/ZIP importer\n"
        )
        return 0

    sub, rest = raw[0], raw[1:]
    if sub == "score":
        return _delegate("cosplaydad.seo.mw_seo_engine", rest or ["--help"])
    if sub == "build-pwa":
        if not rest:
            from cosplaydad.config import find_workspace_root

            pwa = str(find_workspace_root() / "pwa_public")
            rest = ["--src", pwa, "--out", pwa, "--sanitize-catalog", "--verify"]
        return _delegate("cosplaydad.seo.pwa_seo_compiler", rest)
    if sub == "links-hub":
        return _delegate("cosplaydad.seo.links_hub_seo", rest or ["--help"])
    if sub == "rescue-report":
        from cosplaydad.seo import catalog_seo_rescuer as resc

        out_dir = Path(rest[0]) if rest and not rest[0].startswith("-") else None
        res = resc.run_audit()
        if out_dir is not None:
            out_dir.mkdir(parents=True, exist_ok=True)
            resc.STAGING = out_dir
        exported = resc.export_all(res)
        print(json.dumps({"total_audited": len(res["models"]), "top15": len(res["top15"]), "exported": {k: str(v) for k, v in exported.items()}}, indent=2))
        return 0
    if sub == "pins":
        from cosplaydad.config import find_workspace_root
        from cosplaydad.seo.pinterest_pin_factory import build_contact_sheet, generate_all_pins
        from cosplaydad.seo.social_seo_copygen import generate_all_social_assets

        out_dir = Path(rest[0]) if rest and not rest[0].startswith("-") else (find_workspace_root() / "_local_blitz_staging" / "seo_final_handoff")
        out_dir.mkdir(parents=True, exist_ok=True)
        pin_res = generate_all_pins(out_dir / "pins")
        sheet = build_contact_sheet(pin_res, out_dir / "pins_contact_sheet.jpg")
        soc = generate_all_social_assets(out_dir)
        print(json.dumps({"pins_generated": len(pin_res), "contact_sheet": str(sheet), "social_files": [str(p) for p in soc.values()] if isinstance(soc, dict) else str(soc)}, indent=2))
        return 0
    if sub == "telemetry":
        return _delegate("cosplaydad.seo.seo_telemetry", rest or ["--help"])

    print(f"Unknown `cd3d seo` subcommand: {sub!r}. Run `cd3d seo --help`.")
    return 2


if __name__ == "__main__":
    raise SystemExit(cli_main())
