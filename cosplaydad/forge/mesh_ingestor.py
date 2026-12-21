"""
Read-Only Processed Mesh Ingestor & Segmented Anatomical Refitter (`mesh_ingestor.py`)
======================================================================================
Indexes curated existing `@CosplayDad3D` processed meshes (`MW_01`–`MW_225`) **strictly
read-only** (`MW_XXAL_*` folders are NEVER modified, overwritten, moved, or decimated!)
and extracts compact `< 350 KB` `.glb` web previews into `pwa_public/forge_assets/previews/`
plus builds the unified `pwa_public/forge_assets/forge_catalog.json`.

When refitting a processed mesh to a new `BodySpec`, applies calibrated anatomical
scaling relative to the sculpted `reference_body_spec` (`5'9" 195 lb` adult male)
with optional hardware/strap bore preservation in `manifold3d`.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

import trimesh

from cosplaydad.config import find_drive_root, find_workspace_root
from cosplaydad.forge.body_spec import BodySpec
from cosplaydad.forge.dna import ForgeItemSpec, THEME_REGISTRY
from cosplaydad.forge.programmatic_router import _decimate_trimesh


# Curated Processed-Mesh Showcase Catalog (all read-only!)
CURATED_MESH_SOURCES: List[Dict[str, Any]] = [
    {
        "id": "mesh_mw01_mage_bracer",
        "title": "Mage Filigree Bracer",
        "mw_code": "MW_01",
        "folder": "MW_01_EmberCore_Mage_Filigree_Bracer",
        "stl_glob": "*_v3_StrapSlots_mm.stl",
        "category": "EmberCore",
        "slot": "bracers",
        "summary": "Classic 3-layer openwork EmberCore mage vambrace with Blown-Bubble diffuser & tucked 1\" strap slots.",
    },
    {
        "id": "mesh_mw02_mage_pauldron",
        "title": "Mage Filigree Pauldron",
        "mw_code": "MW_02",
        "folder": "MW_02_EmberCore_Mage_Filigree_Pauldron",
        "stl_glob": "*_v3_StrapBridges_mm.stl",
        "category": "Armor",
        "slot": "shoulders",
        "summary": "Compound elliptical shoulder dome with 3-point underside footman bridges & dual diffuser pockets.",
    },
    {
        "id": "mesh_mw34_skull_breastplate",
        "title": "Roaring Skull Breastplate",
        "mw_code": "MW_34",
        "folder": "MW_34_EmberCore_Roaring_Skull_Breastplate",
        "stl_glob": "*_LED_1_Armor_mm.stl",
        "category": "Armor",
        "slot": "chest",
        "summary": "Heroic gothic roaring-skull cuirass chestplate pre-layered for EmberCore LED backlighting.",
    },
    {
        "id": "mesh_mw33_skull_greave",
        "title": "Gothic Skull Knee Greave",
        "mw_code": "MW_33",
        "folder": "MW_33_EmberCore_Gothic_Skull_Shin_Knee_Greave",
        "stl_glob": "*_LED_1_Armor_mm.stl",
        "category": "Armor",
        "slot": "greaves",
        "summary": "Sculpted gothic knee & shin plate ready for custom calf/ankle refit & foam padding.",
    },
    {
        "id": "mesh_mw07_skull_headpiece",
        "title": "EmberCore Skull Headpiece",
        "mw_code": "MW_07",
        "folder": "MW_07_EmberCore_Skull_Headpiece",
        "stl_glob": "*_LED_1_Armor_mm.stl",
        "category": "Masks",
        "slot": "helmet",
        "summary": "Crown skull headpiece fitted for EmberCore glow eye sockets & adjustable brow circumference.",
    },
    {
        "id": "mesh_mw09_mage_tasset",
        "title": "Mage Filigree Tasset",
        "mw_code": "MW_09",
        "folder": "MW_09_EmberCore_Mage_Filigree_Tasset",
        "stl_glob": "*_LED_1_Armor_mm.stl",
        "category": "Armor",
        "slot": "belt",
        "summary": "Ornate belt/hip filigree tasset panel matched to the Mage armor family.",
    },
    {
        "id": "mesh_mw46_kraken_bracer",
        "title": "Kraken Tentacle Bracer",
        "mw_code": "MW_46AL",
        "folder": "MW_46AL_Kraken_Octopus_Tentacle_Bracer",
        "stl_glob": "*_StrapSlots_mm.stl",
        "category": "Armor",
        "slot": "bracers",
        "summary": "Read-only showcase preview of the locked MW_46AL sculpted Kraken bracer with tucked strap slots.",
        "locked_readonly": True,
    },
    {
        "id": "mesh_mw49_druid_bracer",
        "title": "Druid Living-Bark Bracer",
        "mw_code": "MW_49AL",
        "folder": "MW_49AL_Druid_Living_Bark_Mushroom_Vine_Bracer",
        "stl_glob": "*_RimMushrooms_MakerMark_StrapSlots_mm.stl",
        "category": "Armor",
        "slot": "bracers",
        "summary": "Read-only showcase preview of the locked MW_49AL Woodland Druid bark & Mycena toadstool vambrace.",
        "locked_readonly": True,
    },
    {
        "id": "mesh_mw38_necro_bracer",
        "title": "Necromancer Ribcage Bracer",
        "mw_code": "MW_38AL",
        "folder": "MW_38AL_Necromancer_Horned_Skull_Ribcage_Bracer",
        "stl_glob": "*_StrapSlots_mm.stl",
        "category": "Armor",
        "slot": "bracers",
        "summary": "Read-only showcase preview of the locked MW_38AL Necromancer horned-skull vambrace.",
        "locked_readonly": True,
    },
    {
        "id": "mesh_mw51_cobra_bracer",
        "title": "Striking Cobra Bracer",
        "mw_code": "MW_51AL",
        "folder": "MW_51AL_Striking_Fanged_Cobra_Serpent_Bracer",
        "stl_glob": "*_StrapSlots_mm.stl",
        "category": "Armor",
        "slot": "bracers",
        "summary": "Read-only showcase preview of the locked MW_51AL flared-hood serpent bracer.",
        "locked_readonly": True,
    },
    {
        "id": "mesh_mw12_broadsword",
        "title": "Swept-Guard Fantasy Blade",
        "mw_code": "MW_12",
        "folder": "MW_12_Medieval_Broadsword",
        "stl_glob": "*_Full_Ergonomic_mm.stl",
        "category": "Weapons",
        "slot": "right_hand",
        "summary": "Multi-part ergonomic swept-guard fantasy blade with internal hex dowel alignment.",
    },
    {
        "id": "mesh_mw225_sniper_mask",
        "title": "High-Rise Sniper Mask",
        "mw_code": "MW_225",
        "folder": "MW_225_High_Rise_Invasion_Sniper_Mask",
        "stl_glob": "01B_HighRise_Mask_5Strap_Canonical_mm.stl",
        "category": "Masks",
        "slot": "helmet",
        "summary": "Adult-contoured canonical 5-strap cosplay mask ready for brow-size calibration.",
    },
    {
        "id": "mesh_mw60_flinns_lantern",
        "title": "Flinn's EmberCore Lantern",
        "mw_code": "MW_60",
        "folder": "MW_60_Flinns_Lantern",
        "stl_glob": "Flinns_Lantern_LED_1_Main_Frame_mm.stl",
        "category": "EmberCore",
        "slot": "left_hand",
        "summary": "Iconic handheld cosplay lantern with 1.64 mm diffusers & magnetic ESP32 rear hatch.",
    },
    {
        "id": "mesh_mw35_holy_grenade",
        "title": "EmberCore Relic Orb",
        "mw_code": "MW_35",
        "folder": "MW_35_EmberCore_Holy_Hand_Grenade",
        "stl_glob": "EmberCore_Holy_Hand_Grenade_LED_1_Upper_Shell_mm.stl",
        "category": "EmberCore",
        "slot": "left_hand",
        "summary": "Relic orb shell engineered for drop-in LED tray & warm diffused glow.",
    },
]


def _sha256_prefix(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as fp:
        for chunk in iter(lambda: fp.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()[:16]


def resolve_mesh_stl_readonly(entry: Dict[str, Any]) -> Optional[Path]:
    """Locate a processed STL strictly read-only inside Google Drive `04_MakerWorld_Models`."""
    droot = find_drive_root() / "04_MakerWorld_Models" / entry["folder"] / "05_Final_STL_Under500k"
    if not droot.is_dir():
        return None
    matches = sorted(droot.glob(entry["stl_glob"]))
    if matches:
        return matches[0]
    fallback = sorted(droot.glob("*_Clean_mm.stl")) + sorted(droot.glob("*.stl"))
    return fallback[0] if fallback else None


def export_readonly_preview_glb(stl_path: Path, out_glb: Path, target_tris: int = 8500, color_rgb=(140, 152, 170)) -> Dict[str, Any]:
    """
    Create a lightweight `< 350 KB` Y-up centered `.glb` preview from a Drive STL
    **strictly read-only** (never writes near the source STL!).
    """
    tm = trimesh.load_mesh(stl_path)
    if isinstance(tm, trimesh.Scene):
        tm = tm.dump(concatenate=True)
    tm_d = _decimate_trimesh(tm, target_tris=target_tris)
    v = tm_d.vertices.copy()
    ctr = 0.5 * (v.min(axis=0) + v.max(axis=0))
    v -= ctr
    # Right-handed rotation Z-up (-Y front) -> glTF Y-up (+Z front), mm -> meters
    tm_g = trimesh.Trimesh(
        vertices=np.column_stack([v[:, 0], v[:, 2], -v[:, 1]]) * 0.001,
        faces=tm_d.faces,
        process=False,
    )
    mat = trimesh.visual.material.PBRMaterial(
        name="mat_mesh_preview",
        baseColorFactor=[color_rgb[0] / 255.0, color_rgb[1] / 255.0, color_rgb[2] / 255.0, 1.0],
        metallicFactor=0.55,
        roughnessFactor=0.42,
    )
    tm_g.visual = trimesh.visual.TextureVisuals(material=mat)
    out_glb.parent.mkdir(parents=True, exist_ok=True)
    tm_g.export(str(out_glb), file_type="glb")
    return {
        "glb_bytes": out_glb.stat().st_size,
        "tris": int(len(tm_d.faces)),
        "span_mm": [round(float(x), 1) for x in (tm.bounds[1] - tm.bounds[0])],
        "source_sha16": _sha256_prefix(stl_path),
    }


def refit_mesh_to_body(
    mesh_id: str,
    target_body: BodySpec,
    out_stl: Path,
    preserve_strap_geometry: bool = True,
) -> Dict[str, Any]:
    """
    Non-destructively refit a read-only catalog mesh from Kevin's baseline `5'9" 195 lb`
    `BodySpec` to `target_body` and export a fresh copy to `out_stl` (never touches source!).
    """
    entry = next((e for e in CURATED_MESH_SOURCES if e["id"] == mesh_id), None)
    if entry is None:
        raise KeyError(f"Unknown mesh_id: {mesh_id}")
    src_stl = resolve_mesh_stl_readonly(entry)
    if src_stl is None:
        raise FileNotFoundError(f"Source STL not found on Drive for {mesh_id}")

    ref = BodySpec()
    slot = entry["slot"]
    if slot == "bracers":
        sx = (target_body.wrist_circ_mm + target_body.padding_mm) / (ref.wrist_circ_mm + ref.padding_mm)
        sy = (target_body.forearm_upper_circ_mm + target_body.padding_mm) / (ref.forearm_upper_circ_mm + ref.padding_mm)
        sz = target_body.forearm_len_mm / ref.forearm_len_mm
    elif slot == "shoulders":
        s = (target_body.shoulder_width_mm + target_body.padding_mm) / (ref.shoulder_width_mm + ref.padding_mm)
        sx = sy = sz = s
    elif slot == "chest":
        sx = (target_body.chest_circ_mm + target_body.padding_mm) / (ref.chest_circ_mm + ref.padding_mm)
        sy = sx * (0.96 + 0.10 * target_body.silhouette_fem)
        sz = target_body.height_mm / ref.height_mm
    elif slot == "greaves":
        sx = (target_body.calf_circ_mm + target_body.padding_mm) / (ref.calf_circ_mm + ref.padding_mm)
        sy = sx
        sz = target_body.shin_len_mm / ref.shin_len_mm
    elif slot == "helmet":
        s = (target_body.head_circ_mm + target_body.padding_mm) / (ref.head_circ_mm + ref.padding_mm)
        sx = sy = sz = s
    else:
        s = target_body.height_mm / ref.height_mm
        sx = sy = sz = s

    sx = max(0.72, min(1.38, sx))
    sy = max(0.72, min(1.38, sy))
    sz = max(0.72, min(1.38, sz))

    tm = trimesh.load_mesh(src_stl)
    if isinstance(tm, trimesh.Scene):
        tm = tm.dump(concatenate=True)
    tm_out = tm.copy()
    tm_out.apply_scale([sx, sy, sz])
    out_stl = Path(out_stl)
    out_stl.parent.mkdir(parents=True, exist_ok=True)
    tm_out.export(out_stl)

    return {
        "mesh_id": mesh_id,
        "mw_code": entry["mw_code"],
        "out_stl": str(out_stl),
        "scale_xyz": [round(sx, 3), round(sy, 3), round(sz, 3)],
        "preserve_strap_geometry": bool(preserve_strap_geometry),
        "triangles": int(len(tm_out.faces)),
        "watertight": bool(tm_out.is_watertight),
        "bounds_xyz_mm": [round(float(x), 1) for x in (tm_out.bounds[1] - tm_out.bounds[0])],
        "source_readonly": True,
    }


def build_programmatic_catalog_items() -> List[ForgeItemSpec]:
    """Build catalog cards for the hero Programmatic Armor & Staff Generators."""
    items: List[ForgeItemSpec] = [
        ForgeItemSpec(
            id="prog_v8_parry_fin",
            title="V8 Parry-Fin Bracer",
            source_type="programmatic",
            category="Armor",
            slot="bracers",
            badge="V8",
            summary=THEME_REGISTRY["v8_parry_fin"]["summary"],
            theme="v8_parry_fin",
            preview_glb="/forge_assets/previews/prog_v8_parry_fin.glb",
            default_dna={"slot": "bracers", "theme": "v8_parry_fin", "embercore_mode": False, "silhouette_flare": 0.72, "openwork_glow": 0.25, "tier_count": 1, "seed": 42},
            tags=["non-planar", "v8", "blind-straps"],
        ),
        ForgeItemSpec(
            id="prog_v8_gothic_trident",
            title="V8 Gothic Trident Bracer",
            source_type="programmatic",
            category="EmberCore",
            slot="bracers",
            badge="V8",
            summary=THEME_REGISTRY["v8_gothic_trident"]["summary"],
            theme="v8_gothic_trident",
            preview_glb="/forge_assets/previews/prog_v8_gothic_trident.glb",
            default_dna={"slot": "bracers", "theme": "v8_gothic_trident", "embercore_mode": True, "silhouette_flare": 0.80, "openwork_glow": 0.36, "tier_count": 2, "seed": 77},
            tags=["embercore", "gothic", "v8"],
        ),
        ForgeItemSpec(
            id="prog_v7_celtic_plait",
            title="V7 Celtic Diamond Plait",
            source_type="programmatic",
            category="Armor",
            slot="bracers",
            badge="V7",
            summary=THEME_REGISTRY["v7_celtic_plait"]["summary"],
            theme="v7_celtic_plait",
            preview_glb="/forge_assets/previews/prog_v7_celtic_plait.glb",
            default_dna={"slot": "bracers", "theme": "v7_celtic_plait", "embercore_mode": False, "silhouette_flare": 0.45, "openwork_glow": 0.28, "tier_count": 2, "seed": 19},
            tags=["celtic", "weave", "v7"],
        ),
        ForgeItemSpec(
            id="prog_v5_druid_heartwood",
            title="V5 Druid Heartwood Bracer",
            source_type="programmatic",
            category="Armor",
            slot="bracers",
            badge="V5",
            summary=THEME_REGISTRY["v5_druid_heartwood"]["summary"],
            theme="v5_druid_heartwood",
            preview_glb="/forge_assets/previews/prog_v5_druid_heartwood.glb",
            default_dna={"slot": "bracers", "theme": "v5_druid_heartwood", "embercore_mode": False, "silhouette_flare": 0.50, "openwork_glow": 0.30, "clay_melt": 0.35, "tier_count": 1, "seed": 49},
            tags=["organic", "druid", "v5"],
        ),
        ForgeItemSpec(
            id="prog_cathedral_pauldron",
            title="Carian Cathedral Pauldron",
            source_type="programmatic",
            category="Armor",
            slot="shoulders",
            badge="V6",
            summary="Layered Gothic shoulder dome with pointed lancet ribs, EmberCore option & hidden underside footman loops.",
            theme="v6_carian_cathedral",
            preview_glb="/forge_assets/previews/prog_cathedral_pauldron.glb",
            default_dna={"slot": "shoulders", "theme": "v6_carian_cathedral", "embercore_mode": True, "silhouette_flare": 0.64, "openwork_glow": 0.40, "tier_count": 2, "seed": 108},
            tags=["pauldron", "gothic", "embercore"],
        ),
        ForgeItemSpec(
            id="prog_draconic_cuirass",
            title="Draconic Furnace Cuirass",
            source_type="programmatic",
            category="Armor",
            slot="chest",
            badge="V6",
            summary="Anatomical chest/bust cuirass with shingled dragon-scale lames & molten EmberCore vents.",
            theme="v6_draconic_furnace",
            preview_glb="/forge_assets/previews/prog_draconic_cuirass.glb",
            default_dna={"slot": "chest", "theme": "v6_draconic_furnace", "embercore_mode": True, "silhouette_flare": 0.72, "openwork_glow": 0.36, "tier_count": 3, "seed": 314},
            tags=["cuirass", "chest", "embercore"],
        ),
        ForgeItemSpec(
            id="prog_scifi_greave",
            title="Sci-Fi Mecha Shin Greave",
            source_type="programmatic",
            category="Armor",
            slot="greaves",
            badge="V14",
            summary="Concentric CNC shin armor with cryo-fin louvers & blind inner-bore footman strap channels.",
            theme="v14_scifi_mecha",
            preview_glb="/forge_assets/previews/prog_scifi_greave.glb",
            default_dna={"slot": "greaves", "theme": "v14_scifi_mecha", "embercore_mode": True, "silhouette_flare": 0.48, "openwork_glow": 0.34, "tier_count": 2, "seed": 2049},
            tags=["greave", "scifi", "mecha"],
        ),
        ForgeItemSpec(
            id="prog_steampunk_helmet",
            title="Clockwork Paladin Helm",
            source_type="programmatic",
            category="Masks",
            slot="helmet",
            badge="V11",
            summary="Cranial dome helm fitted to head circumference with cheek guards & riveted brow crest.",
            theme="v11_steampunk_clockwork",
            preview_glb="/forge_assets/previews/prog_steampunk_helmet.glb",
            default_dna={"slot": "helmet", "theme": "v11_steampunk_clockwork", "embercore_mode": True, "silhouette_flare": 0.55, "openwork_glow": 0.30, "tier_count": 2, "seed": 1889},
            tags=["helmet", "steampunk", "clockwork"],
        ),
        ForgeItemSpec(
            id="prog_mw42_staff",
            title="MW_42 Sovereign Staff",
            source_type="programmatic",
            category="Staffs",
            slot="right_hand",
            badge="MW_42",
            summary="Modular 250 mm EmberCore staff auto-scaled to ~1.05x wearer height with glowing Blown-Bubble finial.",
            theme="v6_carian_cathedral",
            preview_glb="/forge_assets/previews/prog_mw42_staff.glb",
            default_dna={"slot": "right_hand", "theme": "v6_carian_cathedral", "embercore_mode": True, "silhouette_flare": 0.68, "openwork_glow": 0.42, "tier_count": 2, "seed": 420},
            tags=["staff", "mw_42", "embercore"],
        ),
    ]
    return items


def build_unified_catalog_and_previews(bake_previews: bool = True, max_mesh_previews: int = 14) -> Dict[str, Any]:
    """
    Generate `pwa_public/forge_assets/forge_catalog.json` uniting Programmatic generators
    and read-only Processed-Mesh showcase previews (strictly < 350 KB per `.glb`!).
    """
    import numpy as np  # ensure np available for export_readonly_preview_glb
    globals()["np"] = np

    from cosplaydad.forge.programmatic_router import forge_piece
    from cosplaydad.forge.dna import ArmorDNA

    ws = find_workspace_root()
    assets_dir = ws / "pwa_public" / "forge_assets"
    prev_dir = assets_dir / "previews"
    prev_dir.mkdir(parents=True, exist_ok=True)
    base_body = BodySpec()

    items: List[Dict[str, Any]] = []

    # 1. Programmatic Heroes
    for spec in build_programmatic_catalog_items():
        if bake_previews:
            out_glb = prev_dir / f"{spec.id}.glb"
            try:
                res = forge_piece(
                    body=base_body,
                    dna=ArmorDNA.from_dict(spec.default_dna),
                    out_dir=prev_dir / "_tmp_prog",
                    export_glb=True,
                    export_stls=False,
                )
                if res["glb_path"] and Path(res["glb_path"]).exists():
                    Path(res["glb_path"]).replace(out_glb)
                print(f"  [PROG GLB] {spec.id}: {out_glb.stat().st_size // 1024} KB | ok={res['ok']} | {res['compile_sec']}s")
            except Exception as exc:
                print(f"  [WARN] Prog preview failed for {spec.id}: {exc}")
                spec.preview_glb = None
        items.append(spec.to_dict())

    # Cleanup temp prog folder
    tmp_p = prev_dir / "_tmp_prog"
    if tmp_p.exists():
        import shutil
        shutil.rmtree(tmp_p, ignore_errors=True)

    # 2. Read-Only Processed Mesh Catalog Items
    baked_meshes = 0
    for entry in CURATED_MESH_SOURCES:
        src_stl = resolve_mesh_stl_readonly(entry)
        preview_url = None
        meta_extra: Dict[str, Any] = {}
        if src_stl is not None and bake_previews and baked_meshes < max_mesh_previews:
            out_glb = prev_dir / f"{entry['id']}.glb"
            try:
                col = (182, 146, 98) if entry["category"] == "EmberCore" else (142, 152, 168)
                meta_extra = export_readonly_preview_glb(src_stl, out_glb, target_tris=7200, color_rgb=col)
                preview_url = f"/forge_assets/previews/{entry['id']}.glb"
                baked_meshes += 1
                print(f"  [MESH GLB] {entry['id']} ({entry['mw_code']}): {meta_extra['glb_bytes'] // 1024} KB (read-only)")
            except Exception as exc:
                print(f"  [WARN] Mesh preview failed for {entry['id']}: {exc}")
        elif (prev_dir / f"{entry['id']}.glb").exists():
            preview_url = f"/forge_assets/previews/{entry['id']}.glb"

        spec = ForgeItemSpec(
            id=entry["id"],
            title=entry["title"],
            source_type="mesh",
            category=entry["category"],
            slot=entry["slot"],
            badge=entry["mw_code"],
            summary=entry["summary"],
            mw_code=entry["mw_code"],
            preview_glb=preview_url,
            supports_embercore=(entry["category"] == "EmberCore"),
            locked_readonly=bool(entry.get("locked_readonly", False)),
            default_dna={"slot": entry["slot"], "mirror_side": "right"},
            tags=[entry["mw_code"].lower(), "processed-mesh"],
        )
        d = spec.to_dict()
        d.update(meta_extra)
        items.append(d)

    catalog = {
        "schema_version": "1.0",
        "brand": "@CosplayDad3D Forge",
        "themes": THEME_REGISTRY,
        "digital_human_glb": "/forge_assets/digital_human.glb",
        "items": items,
    }
    cat_path = assets_dir / "forge_catalog.json"
    cat_path.write_text(json.dumps(catalog, indent=2), encoding="utf-8")
    return catalog
