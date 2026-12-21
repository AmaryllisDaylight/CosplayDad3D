"""
CLI for the @CosplayDad3D Organic CC0 Donor Vault & Chimera Forge (`cd3d vault`)
================================================================================
Examples:
    cd3d vault search "wolf skull"
    cd3d vault search "dead tree" --sources polyhaven
    cd3d vault fetch polyhaven:dead_tree_trunk --category wood --render
    cd3d vault fetch smithsonian:<id> --category skulls --render
    cd3d vault list
    cd3d vault register-local my_scan.stl --title "Backyard Gnarled Root" --category wood
    cd3d vault audit-novelty forged.stl --donors raw1.stl raw2.stl --transforms tps_anatomical_warp chimera_splice
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Optional, Sequence

from cosplaydad.cad.organic_vault.chimera import verify_transformative_divergence
from cosplaydad.cad.organic_vault.sources import (
    VALID_CATEGORIES,
    fetch_donor,
    find_vault_root,
    list_vault_donors,
    register_local_scan,
    search_donors,
)


def _cmd_search(args: argparse.Namespace) -> int:
    sources = [s.strip() for s in args.sources.split(",") if s.strip()]
    results = search_donors(
        args.query,
        sources=sources,
        limit=args.limit,
        refresh_cache=args.refresh,
    )
    if args.json:
        print(json.dumps([r.to_dict() for r in results], indent=2))
        return 0
    if not results:
        print(f"No CC0 results for {args.query!r} across {sources}.")
        return 0
    print(f"Found {len(results)} CC0 donor candidates for {args.query!r}:")
    for r in results:
        tris = f"{r.triangles:,} tris" if r.triangles else "mesh"
        print(f"  [{r.qualified_id}]  {r.title}  |  {r.license}  |  {tris}")
        if r.authors:
            print(f"      by {r.authors}  ({r.source_url})")
    return 0


def _cmd_fetch(args: argparse.Namespace) -> int:
    prov = fetch_donor(
        args.qualified_id,
        category=args.category,
        target_span_mm=args.span_mm,
        render_preview=args.render,
    )
    print(json.dumps(prov.to_dict(), indent=2))
    return 0


def _cmd_list(args: argparse.Namespace) -> int:
    root = find_vault_root()
    donors = list_vault_donors(root, category=args.category)
    if args.json:
        print(json.dumps([d.to_dict() for d in donors], indent=2))
        return 0
    print(f"Organic CC0 Donor Vault ({root}) — {len(donors)} cached donor(s):")
    for d in donors:
        print(f"  [{d.category:<9}] {d.donor_id:<48} | {d.license:<7} | {d.raw_triangles:>7,} tris | {d.title}")
    return 0


def _cmd_register_local(args: argparse.Namespace) -> int:
    prov = register_local_scan(
        Path(args.mesh),
        title=args.title,
        category=args.category,
        license_str=args.license,
        target_span_mm=args.span_mm,
        render_preview=args.render,
    )
    print(json.dumps(prov.to_dict(), indent=2))
    return 0


def _cmd_audit_novelty(args: argparse.Namespace) -> int:
    res = verify_transformative_divergence(
        Path(args.final_stl),
        [Path(p) for p in args.donors],
        transforms_applied=args.transforms or [],
    )
    print(json.dumps(res.to_dict(), indent=2))
    return 0 if res.passed else 1


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(prog="cd3d vault", description="CC0 Organic Donor Vault & Chimera Forge")
    sub = ap.add_subparsers(dest="action", required=True)

    p_search = sub.add_parser("search", help="Search verified CC0 organic scan sources")
    p_search.add_argument("query", help="Search terms (e.g. 'wolf skull', 'tree trunk', 'gargoyle')")
    p_search.add_argument("--sources", default="smithsonian,polyhaven,sketchfab_cc0,local")
    p_search.add_argument("--limit", type=int, default=12)
    p_search.add_argument("--refresh", action="store_true", help="Force refresh cached remote catalogs")
    p_search.add_argument("--json", action="store_true")
    p_search.set_defaults(func=_cmd_search)

    p_fetch = sub.add_parser("fetch", help="Download a CC0 donor into the Drive vault as normalized STL")
    p_fetch.add_argument("qualified_id", help="Format: '<source>:<item_id>' (e.g. 'polyhaven:dead_tree_trunk')")
    p_fetch.add_argument("--category", choices=VALID_CATEGORIES, default=None)
    p_fetch.add_argument("--span-mm", type=float, default=150.0)
    p_fetch.add_argument("--render", action="store_true", help="Also render a 4-view matte-clay contact sheet")
    p_fetch.set_defaults(func=_cmd_fetch)

    p_list = sub.add_parser("list", help="List cached CC0 donors in the local/Drive vault")
    p_list.add_argument("--category", choices=VALID_CATEGORIES, default=None)
    p_list.add_argument("--json", action="store_true")
    p_list.set_defaults(func=_cmd_list)

    p_reg = sub.add_parser("register-local", help="Register your own physical 3D scan or local CC0 mesh")
    p_reg.add_argument("mesh", help="Path to .stl/.glb/.obj/.gltf")
    p_reg.add_argument("--title", required=True)
    p_reg.add_argument("--category", choices=VALID_CATEGORIES, default="misc")
    p_reg.add_argument("--license", default="user_original")
    p_reg.add_argument("--span-mm", type=float, default=150.0)
    p_reg.add_argument("--render", action="store_true")
    p_reg.set_defaults(func=_cmd_register_local)

    p_aud = sub.add_parser("audit-novelty", help="Run the hard Anti-Clone Transformative Novelty Gate")
    p_aud.add_argument("final_stl", help="Path to transformed derivative STL")
    p_aud.add_argument("--donors", nargs="+", required=True, help="Paths to raw donor STLs")
    p_aud.add_argument("--transforms", nargs="*", default=[], help="Substantive transforms applied")
    p_aud.set_defaults(func=_cmd_audit_novelty)

    args = ap.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
