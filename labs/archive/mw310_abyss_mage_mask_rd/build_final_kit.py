#!/usr/bin/env python3
"""
Final Ergonomic Cosplay Kit Builder — Abyss Mage Mask (Genshin Impact)
======================================================================
Starts strictly from the AutoLab-locked Sculptural Champion (`R3`) parameters and adds:
  1. 2 pre-slotted hidden internal supra-auricular temple Footman strap bridges
     (`3/4"` / 20 mm elastic -> `21.8 x 3.8 mm` zero-support diamond-tip tunnel,
     strict Topological Genus Lock `genus 2 -> 4`, zero exterior cheek poke!).
  2. Official `@CosplayDad3D` Primary Armorer's Shield (`COSPLAY / DAD 3D`, 22.0 mm wide,
     0.68 mm 45-deg self-supporting V-groove) debossed on the hidden inner center forehead.
  3. Complete quantitative Adult Head Mannequin fit & collision audit WITH bridges installed.
  4. Standard `@CosplayDad3D` v2.0 Long-Lever 3-Prong Fastex Side-Release Mask Buckle Kit
     (`cosplaydad.cad.mask_buckle`, `3/4"` / `21.4 mm` strap slot, 0 supports, dead-flat `Z = 0`).
  5. Multi-plate Bambu Studio `.3mf` kit via canonical `cosplaydad.cad.pack_3mf`!
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import manifold3d as m3d
import numpy as np

from cosplaydad.cad import mask_buckle, pack_3mf
from cosplaydad.cad.stl_io import audit_dfam_part, audit_prop_stl, export_binary_stl_from_manifold

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_abyss_mage_mask import (
    BP_JSON,
    BP_JSON_PLAGUE,
    SESSION_DIR,
    AbyssMageMaskBuilder,
    MaskParams,
    audit_manifold,
    audit_mannequin_fit,
    orient_for_print,
)

KIT_DIR = SESSION_DIR / "04_Final_Kit"
STL_DIR = KIT_DIR / "05_Final_STL_Under500k"
BMF_DIR = KIT_DIR / "06_Bambu_3MF_Profile"
ANAT_DIR = KIT_DIR / "04_Anatomical_Working"


def _center_xy_z0(m: m3d.Manifold) -> m3d.Manifold:
    bb = m.bounding_box()
    return m.translate([-0.5 * (bb[0] + bb[3]), -0.5 * (bb[1] + bb[4]), -bb[2]])


def load_champion_params() -> tuple[str, dict]:
    champ = json.loads((SESSION_DIR / "03_Champion" / "champion.json").read_text(encoding="utf-8"))
    rid = champ["round_id"]
    params_path = SESSION_DIR / "01_Rounds" / rid / "input_params.json"
    if not params_path.is_file():
        params_path = SESSION_DIR / "01_Rounds" / rid / "params.json"
    raw = json.loads(params_path.read_text(encoding="utf-8"))
    return rid, raw


def build_final_kit(do_pack_3mf: bool = True) -> dict:
    for d in (KIT_DIR, STL_DIR, BMF_DIR, ANAT_DIR):
        d.mkdir(parents=True, exist_ok=True)

    champ_id, raw_params = load_champion_params()
    print(f"==========================================================================", flush=True)
    print(f"  Building Final Abyss Mage Mask Kit from Locked Champion: {champ_id}", flush=True)
    print(f"==========================================================================", flush=True)

    # Enable ergonomic hardware on exact locked Champion sculpture!
    hw_params = dict(raw_params)
    hw_params.update(
        {
            "include_bridges": True,
            "include_makers_mark": True,
            "bridge_z_mm": 94.0,         # Optimal XL temple bridge height (4.16mm min clear, 0mm3 clash, 0 eye intrusion!)
            "makers_mark_z_mm": 134.0,   # Smooth hidden inner center forehead clear zone!
            "makers_mark_w_mm": 22.0,    # >= 20 mm official Armorer's Shield!
            "makers_mark_depth_mm": 0.68,
            "bed_recline_deg": 19.3,     # Exact 3-point PEI tripod for R7B short plague beak (z0=206.7mm2, 142x163mm span, tip_ratio=1.04, ovh55=3.53%, qa_pass=True!)
            "bed_shave_mm": 1.05,        # Tiny hidden flat landing pads at Z=0!
        }
    )
    params = MaskParams(**hw_params)
    (KIT_DIR / "final_kit_params.json").write_text(json.dumps(params.to_dict(), indent=2), encoding="utf-8")

    # 1. Build Anatomical Mask WITH Hidden Temple Bridges & Inner Armorer's Shield
    print("\n[1/4] Building ergonomic Champion mask with 2 hidden temple bridges (Genus Lock) + COSPLAY/DAD 3D shield...", flush=True)
    bp_use = BP_JSON_PLAGUE if params.use_plague_blueprint else BP_JSON
    builder = AbyssMageMaskBuilder(params=params, bp_path=bp_use)
    m_anat, aud_anat = builder.build_mask_anatomical()

    # Check exact bridge bounds & verify zero front protrusion and zero mannequin collision!
    man_fit = audit_mannequin_fit(m_anat)
    assert man_fit["mannequin_collision_vol_mm3"] < 0.01, (
        f"Hardware mask collides with Adult Head Mannequin by {man_fit['mannequin_collision_vol_mm3']} mm3!"
    )
    assert man_fit["landmark_clearances_mm"]["Right_Pupil"] == "OPEN_WINDOW"
    assert man_fit["landmark_clearances_mm"]["Left_Pupil"] == "OPEN_WINDOW"

    # Export anatomical coordinate STL for 6-angle mannequin studio render!
    anat_stl = ANAT_DIR / "Abyss_Mage_Mask_Final_Anat.stl"
    export_binary_stl_from_manifold(m_anat, anat_stl)

    # 2. Orient mask upright-reclined for zero-stair-step PEI printing + audit!
    print("\n[2/4] Orienting mask for Bambu 256mm bed & generating v2.0 Fastex Side-Release Buckle STLs...", flush=True)
    m_print = orient_for_print(m_anat, recline_deg=params.bed_recline_deg, shave_mm=params.bed_shave_mm)
    aud_print = audit_manifold(m_print, "01_Abyss_Mage_Mask_Print", expected_islands=1)
    assert aud_print["genus"] == aud_anat["genus"], "Print orientation shave changed topology!"

    stl_mask = STL_DIR / "01_Abyss_Mage_Mask_Adult_Wearable_mm.stl"
    export_binary_stl_from_manifold(m_print, stl_mask)

    # Build standard @CosplayDad3D v2.0 Long-Lever 3-Prong Fastex Buckle (3/4" = 21.4 mm elastic!)
    b2 = mask_buckle.build_side_release_buckle(strap_w=21.4, top_strap_hub=False)
    m_male = _center_xy_z0(b2["male_print"])
    m_fem = _center_xy_z0(b2["female_print"])
    aud_male = audit_manifold(m_male, "02A_Buckle_Male_Print", expected_islands=1)
    aud_fem = audit_manifold(m_fem, "02B_Buckle_Female_Print", expected_islands=1)

    stl_male = STL_DIR / "02A_Buckle_Male_ClickPlug_3_4in_mm.stl"
    stl_fem = STL_DIR / "02B_Buckle_Female_2Way_Socket_3_4in_mm.stl"
    export_binary_stl_from_manifold(m_male, stl_male)
    export_binary_stl_from_manifold(m_fem, stl_fem)

    # Export locked buckle pair into anatomical working dir for renders
    export_binary_stl_from_manifold(_center_xy_z0(b2["male_locked"]), ANAT_DIR / "Buckle_Male_Locked.stl")
    export_binary_stl_from_manifold(_center_xy_z0(b2["female_locked"]), ANAT_DIR / "Buckle_Female_Locked.stl")

    # 3. Run canonical `audit_prop_stl` + `audit_dfam_part` on EVERY exported STL
    print("\n[3/4] Running strict STL & DfAM QA audits on all 3 print-ready STLs...", flush=True)
    stl_qa = {}
    for p_stl in (stl_mask, stl_male, stl_fem):
        qa = audit_prop_stl(p_stl)
        dfam = audit_dfam_part(p_stl)
        print(
            f"  [STL QA] {p_stl.name}: closed={qa['is_closed_manifold']} islands={qa['islands']} "
            f"dims={qa['dims_mm']} z0_area={dfam['z0_area_mm2']}mm2 ovh55={dfam['overhang_gt55_pct']}% "
            f"fits256={dfam['fits_bambu_bed']} issues={dfam['issues']}",
            flush=True,
        )
        assert qa["is_closed_manifold"] and qa["islands"] == 1
        assert dfam["fits_bambu_bed"]
        stl_qa[p_stl.name] = {"qa": qa, "dfam": dfam}

    # 4. Pack 2-plate Bambu Studio `.3mf` via canonical `cosplaydad.cad.pack_3mf`!
    out_3mf = BMF_DIR / "Abyss_Mage_Mask_Genshin_Impact_Complete_Kit_256mm.3mf"
    if do_pack_3mf:
        print("\n[4/4] Packing verified 2-plate Bambu Studio `.3mf` via cosplaydad.cad.pack_3mf...", flush=True)
        manifest = {
            "title": "Abyss Mage Mask (Genshin Impact) - Adult Wearable Kit + v2.0 Fastex Buckle (256mm)",
            "output": str(out_3mf),
            "filaments": ["#F4F4F4", "#1C1E22"],
            "audit": True,
            "plates": [
                {
                    "name": "Plate 1 - Abyss Mage Mask (Adult Wearable, White Matte PLA)",
                    "color": "#F4F4F4",
                    "filament_idx": 1,
                    "preset": "armor_tree_brim",
                    "objects": [
                        {
                            "stl": str(stl_mask),
                            "name": "01_Abyss_Mage_Mask_Adult_Wearable",
                            "x": 128.0,
                            "y": 128.0,
                        },
                    ],
                },
                {
                    "name": "Plate 2 - v2.0 Side-Release Mask Buckle Kit 3/4in (Zero Support, Black PLA)",
                    "color": "#1C1E22",
                    "filament_idx": 2,
                    "preset": "zero_support",
                    "objects": [
                        {
                            "stl": str(stl_male),
                            "name": "02A_Buckle_Male_ClickPlug_3_4in",
                            "x": 92.0,
                            "y": 128.0,
                        },
                        {
                            "stl": str(stl_fem),
                            "name": "02B_Buckle_Female_2Way_Socket_3_4in",
                            "x": 164.0,
                            "y": 128.0,
                        },
                    ],
                },
            ],
        }
        man_path = BMF_DIR / "abyss_mage_mask_3mf_manifest.json"
        man_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        pack_3mf.pack_from_manifest(man_path)

    summary = {
        "asset_id": "Abyss_Mage_Mask_Genshin_Impact",
        "sculptural_champion": champ_id,
        "cad_source": "100% Hand-Coded Programmatic Analytical CAD + manifold3d (Zero Tripo / Zero AIGC)",
        "makers_mark": "Primary Armorer's Shield (COSPLAY / DAD 3D), 22.0 mm wide, 0.68 mm 45-deg V-groove on hidden inner forehead",
        "strap_bridges": "2x pre-slotted hidden supra-auricular temple Footman bridges (21.8 x 3.8 mm for 3/4in elastic, Topological Genus Lock 2 -> 4)",
        "buckle_specs": b2["specs"],
        "mannequin_fit_with_hardware": man_fit,
        "stl_qa": stl_qa,
        "anatomical_stl": str(anat_stl),
        "kit_3mf": str(out_3mf) if do_pack_3mf else None,
    }
    (KIT_DIR / "final_kit_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"\n[DONE] Final kit built & audited -> {KIT_DIR}", flush=True)
    return summary


if __name__ == "__main__":
    no_pack = "--no-pack" in sys.argv
    build_final_kit(do_pack_3mf=not no_pack)
