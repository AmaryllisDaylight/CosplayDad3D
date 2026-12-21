"""
CLI for the @CosplayDad3D Organic 3D Donor Vault & Forge (`cd3d vault`)
=======================================================================
Examples:
    cd3d vault search "dragon skull"                   # Searches Smithsonian, Poly Haven, Sketchfab, MorphoSource & local!
    cd3d vault search "whale" --sources smithsonian,morphosource
    cd3d vault search "gargoyle" --sources sketchfab,scantheworld
    cd3d vault search "skull" --license-filter cc0     # Optional CC0-only filter
    cd3d vault fetch polyhaven:anthurium_botany_01 --category plants
    cd3d vault generate-human --part bust --style elf --render
    cd3d vault solidify leaf.stl --out leaf_solid_2mm.stl --wall-mm 2.0
    cd3d vault stamp-relief bark.stl --out bark_sleeve.stl --kind cylinder --depth-mm 3.2
    cd3d vault register-local downloaded.stl --title "Dragon Head Base" --category creatures --source-url "https://..."
    cd3d vault register-nih skull.stl --id 3DPX-000315 --title "Human Cranium"
    cd3d vault list
    cd3d vault check-modified final.stl --donors starting_base.stl
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Optional, Sequence

from cosplaydad.cad.organic_vault.chimera import (
    load_trimesh,
    solidify_botanical_donor,
    stamp_organic_relief_onto_surface,
    verify_transformative_divergence,
)
from cosplaydad.cad.organic_vault.human_anatomy import (
    HUMAN_PARTS,
    HUMAN_STYLE_PRESETS,
    generate_human_donor,
)
from cosplaydad.cad.organic_vault.sources import (
    VALID_CATEGORIES,
    fetch_donor,
    find_vault_root,
    list_vault_donors,
    register_local_scan,
    register_nih3d_scan,
    search_donors,
)
from cosplaydad.cad.parts.wearable_armor import export_binary_stl_from_manifold
from cosplaydad.labs.autolab.mesh_io import audit_prop_stl


def _cmd_search(args: argparse.Namespace) -> int:
    sources = [s.strip() for s in args.sources.split(",") if s.strip()]
    results = search_donors(
        args.query,
        sources=sources,
        limit=args.limit,
        refresh_cache=args.refresh,
        license_filter=args.license_filter,
    )
    if args.json:
        print(json.dumps([r.to_dict() for r in results], indent=2))
        return 0
    if not results:
        print(f"No results for {args.query!r} across {sources}.")
        return 0
    print(f"Found {len(results)} 3D mesh candidates for {args.query!r}:")
    for r in results:
        tris = f"{r.triangles:,} tris" if r.triangles else "mesh"
        print(f"  [{r.qualified_id}]  {r.title}  |  {r.license}  |  {tris}")
        if r.authors or r.source_url:
            print(f"      by {r.authors or r.source}  ({r.source_url})")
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
    print(f"Organic 3D Donor Vault ({root}) — {len(donors)} cached mesh(es):")
    for d in donors:
        print(f"  [{d.category:<9}] {d.donor_id:<52} | {d.license:<14} | {d.raw_triangles:>7,} tris | {d.title}")
    return 0


def _cmd_generate_human(args: argparse.Namespace) -> int:
    macro_ov = {}
    for k in ("gender", "age", "muscle", "weight", "height"):
        val = getattr(args, k, None)
        if val is not None:
            macro_ov[k] = float(val)
    prov = generate_human_donor(
        part=args.part,
        style=args.style,
        title=args.title,
        macro_overrides=macro_ov or None,
        subsurf_levels=args.subsurf,
        target_span_mm=args.span_mm,
        render_preview=args.render,
    )
    print(json.dumps(prov.to_dict(), indent=2))
    return 0


def _cmd_register_local(args: argparse.Namespace) -> int:
    prov = register_local_scan(
        Path(args.mesh),
        title=args.title,
        category=args.category,
        license_str=args.license,
        source_url=args.source_url or "",
        authors=args.authors or "",
        target_span_mm=args.span_mm,
        render_preview=args.render,
        strict_cc0=args.strict_cc0,
    )
    print(json.dumps(prov.to_dict(), indent=2))
    return 0


def _cmd_register_nih(args: argparse.Namespace) -> int:
    prov = register_nih3d_scan(
        Path(args.mesh),
        nih_entry_id=args.id,
        title=args.title,
        license_str=args.license,
        category=args.category,
        target_span_mm=args.span_mm,
        render_preview=args.render,
        strict_cc0=args.strict_cc0,
    )
    print(json.dumps(prov.to_dict(), indent=2))
    return 0


def _cmd_solidify(args: argparse.Namespace) -> int:
    tm = load_trimesh(Path(args.mesh))
    solid = solidify_botanical_donor(tm, wall_mm=args.wall_mm)
    out = Path(args.out)
    export_binary_stl_from_manifold(solid, out, keep_largest_island=False)
    qa = audit_prop_stl(out)
    print(json.dumps({"out": str(out), "wall_mm": args.wall_mm, "qa": qa}, indent=2))
    return 0 if qa.get("is_closed_manifold") else 1


def _cmd_stamp_relief(args: argparse.Namespace) -> int:
    tm = load_trimesh(Path(args.mesh))
    solid = stamp_organic_relief_onto_surface(
        tm,
        target_kind=args.kind,
        relief_depth_mm=args.depth_mm,
        base_thickness_mm=args.base_mm,
        radius_mm=args.radius_mm,
        height_mm=args.height_mm,
        width_mm=args.width_mm,
        dome_bow_mm=args.dome_bow_mm,
        tile_u=args.tile_u,
        tile_v=args.tile_v,
    )
    out = Path(args.out)
    export_binary_stl_from_manifold(solid, out, keep_largest_island=True)
    qa = audit_prop_stl(out)
    print(json.dumps({"out": str(out), "kind": args.kind, "qa": qa}, indent=2))
    return 0 if qa.get("is_closed_manifold") else 1


def _cmd_audit_novelty(args: argparse.Namespace) -> int:
    res = verify_transformative_divergence(
        Path(args.final_stl),
        [Path(p) for p in args.donors],
        transforms_applied=args.transforms or [],
        min_chamfer_pct=args.min_chamfer,
        min_silhouette_diff_pct=args.min_sil_diff,
    )
    print(json.dumps(res.to_dict(), indent=2))
    if args.warn_only:
        return 0
    return 0 if res.passed else 1


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(prog="cd3d vault", description="Open Organic 3D Donor Vault & Forge")
    sub = ap.add_subparsers(dest="action", required=True)

    p_search = sub.add_parser("search", help="Search open 3D mesh libraries (auto Plain-English -> Latin expansion)")
    p_search.add_argument("query", help="Plain English or Latin query (e.g. 'dragon skull', 'whale', 'plant')")
    p_search.add_argument("--sources", default="smithsonian,polyhaven,sketchfab,morphosource,local")
    p_search.add_argument("--license-filter", choices=("all", "by", "cc0"), default="all", help="Sketchfab license filter")
    p_search.add_argument("--limit", type=int, default=10)
    p_search.add_argument("--refresh", action="store_true", help="Force refresh cached remote catalogs")
    p_search.add_argument("--json", action="store_true")
    p_search.set_defaults(func=_cmd_search)

    p_fetch = sub.add_parser("fetch", help="Download a donor into the Drive vault as normalized 150mm STL")
    p_fetch.add_argument("qualified_id", help="Format: '<source>:<item_id>' (e.g. 'polyhaven:dead_tree_trunk')")
    p_fetch.add_argument("--category", choices=VALID_CATEGORIES, default=None)
    p_fetch.add_argument("--span-mm", type=float, default=150.0)
    p_fetch.add_argument("--render", action="store_true", help="Also render a 4-view matte-clay contact sheet")
    p_fetch.set_defaults(func=_cmd_fetch)

    p_list = sub.add_parser("list", help="List cached meshes in the Drive vault")
    p_list.add_argument("--category", choices=VALID_CATEGORIES, default=None)
    p_list.add_argument("--json", action="store_true")
    p_list.set_defaults(func=_cmd_list)

    p_hum = sub.add_parser("generate-human", help="Generate commercial-safe human/face/bust/hand donor via MPFB2")
    p_hum.add_argument("--part", choices=HUMAN_PARTS, default="bust")
    p_hum.add_argument("--style", choices=sorted(HUMAN_STYLE_PRESETS), default="elf")
    p_hum.add_argument("--title", default=None)
    p_hum.add_argument("--gender", type=float, default=None, help="0.0 (fem) .. 1.0 (masc)")
    p_hum.add_argument("--age", type=float, default=None, help="0.0 (young) .. 1.0 (elder)")
    p_hum.add_argument("--muscle", type=float, default=None, help="0.0 .. 1.0")
    p_hum.add_argument("--weight", type=float, default=None, help="0.0 .. 1.0")
    p_hum.add_argument("--height", type=float, default=None, help="0.0 .. 1.0")
    p_hum.add_argument("--subsurf", type=int, default=2)
    p_hum.add_argument("--span-mm", type=float, default=150.0)
    p_hum.add_argument("--render", action="store_true")
    p_hum.set_defaults(func=_cmd_generate_human)

    p_reg = sub.add_parser("register-local", help="Import ANY local starting/reference mesh (.stl/.glb/.obj/.ply)")
    p_reg.add_argument("mesh", help="Path to .stl/.glb/.obj/.gltf/.ply")
    p_reg.add_argument("--title", required=True)
    p_reg.add_argument("--category", choices=VALID_CATEGORIES, default="misc")
    p_reg.add_argument("--license", default="starting_mesh", help="Optional info tag (cc0, cc-by, starting_mesh, reference)")
    p_reg.add_argument("--source-url", default="", help="Optional origin URL for provenance notes")
    p_reg.add_argument("--authors", default="", help="Optional original creator name (useful for CC-BY credit)")
    p_reg.add_argument("--strict-cc0", action="store_true", help="Opt-in strict CC0 enforcement")
    p_reg.add_argument("--span-mm", type=float, default=150.0)
    p_reg.add_argument("--render", action="store_true")
    p_reg.set_defaults(func=_cmd_register_local)

    p_nih = sub.add_parser("register-nih", help="Import a downloaded NIH 3D (3DPX-...) medical mesh")
    p_nih.add_argument("mesh", help="Path to downloaded .stl/.glb/.obj from 3d.nih.gov")
    p_nih.add_argument("--id", required=True, help="NIH 3D Entry ID (e.g. 3DPX-000315)")
    p_nih.add_argument("--title", required=True)
    p_nih.add_argument("--license", default="CC0-1.0")
    p_nih.add_argument("--category", choices=VALID_CATEGORIES, default="medical")
    p_nih.add_argument("--strict-cc0", action="store_true")
    p_nih.add_argument("--span-mm", type=float, default=150.0)
    p_nih.add_argument("--render", action="store_true")
    p_nih.set_defaults(func=_cmd_register_nih)

    p_sol = sub.add_parser("solidify", help="Turn paper-thin scanned plants/leaves/flowers into printable 2mm solids")
    p_sol.add_argument("mesh", help="Path to raw thin botanical .stl/.glb/.obj")
    p_sol.add_argument("--out", required=True, help="Output watertight .stl")
    p_sol.add_argument("--wall-mm", type=float, default=2.0)
    p_sol.set_defaults(func=_cmd_solidify)

    p_st = sub.add_parser("stamp-relief", help="Stamp real organic scan topography onto a cylinder, plate, or dome")
    p_st.add_argument("mesh", help="Path to source organic scan .stl")
    p_st.add_argument("--out", required=True, help="Output watertight relief .stl")
    p_st.add_argument("--kind", choices=("cylinder", "plate", "dome"), default="cylinder")
    p_st.add_argument("--depth-mm", type=float, default=2.8)
    p_st.add_argument("--base-mm", type=float, default=3.2)
    p_st.add_argument("--radius-mm", type=float, default=24.0)
    p_st.add_argument("--height-mm", type=float, default=120.0)
    p_st.add_argument("--width-mm", type=float, default=90.0)
    p_st.add_argument("--dome-bow-mm", type=float, default=18.0)
    p_st.add_argument("--tile-u", type=int, default=1)
    p_st.add_argument("--tile-v", type=int, default=1)
    p_st.set_defaults(func=_cmd_stamp_relief)

    for cmd_name, help_txt in (
        ("check-modified", "Quick sanity check confirming output actually changed vs starting mesh"),
        ("audit-novelty", "Alias for check-modified"),
    ):
        p_aud = sub.add_parser(cmd_name, help=help_txt)
        p_aud.add_argument("final_stl", help="Path to modified output STL")
        p_aud.add_argument("--donors", nargs="+", required=True, help="Path(s) to starting mesh STL(s)")
        p_aud.add_argument("--transforms", nargs="*", default=[], help="Optional list of transforms applied")
        p_aud.add_argument("--min-chamfer", type=float, default=6.0)
        p_aud.add_argument("--min-sil-diff", type=float, default=10.0)
        p_aud.add_argument("--warn-only", action="store_true", help="Always exit 0; print diff report as warning only")
        p_aud.set_defaults(func=_cmd_audit_novelty)

    args = ap.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
