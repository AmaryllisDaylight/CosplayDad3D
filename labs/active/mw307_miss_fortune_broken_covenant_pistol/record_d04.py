#!/usr/bin/env python3
"""Record D04 (R02 vs R05) dual-tier blind verdict via AutoLabSession fail-closed gate."""

import json
from pathlib import Path

from cosplaydad.config import find_drive_root
from cosplaydad.labs.autolab import AutoLabSession

drive = Path(find_drive_root())
session_dir = drive / "05_Concept_Vault_And_Lookbooks" / "MW_307_Miss_Fortune_Pistol_AutoLab"
concept_vert = session_dir / "00_MW307_Concept_Vertical.png"

sess = AutoLabSession(
    session_dir=session_dir,
    asset_id="MW_307_Miss_Fortune_Broken_Covenant_Prestige_Pistol",
    concept_img=concept_vert,
    domain="weapon",
    target_height_mm=370.0,
)

m2 = json.loads((sess.round_dir("R02") / "metrics.json").read_text(encoding="utf-8"))
m5 = json.loads((sess.round_dir("R05") / "metrics.json").read_text(encoding="utf-8"))
blind_key = json.loads((session_dir / "02_Blind_Judge" / "D04_R02_vs_R05_blind_key.json").read_text(encoding="utf-8"))
print("Blind Key:", json.dumps(blind_key, indent=2))

flash_verdict = {
    "winner": "B",
    "margin": "CLEAR",
    "scores": {"A": 7.0, "B": 7.7},
    "why_winner_won": "Option B wins on tighter silhouette conformity and cleaner secondary relief craft: reduced blue/red protrusion at bottom grip pommel and dorsal cowl rear overhang, smoother trefoil dish center with cleaner lobe cusps, crisper twin-chevron filigree, sleeker cowl rear beak, cleaner trigger guard faceting, and smoother dorsal cowl top surface.",
    "winner_bottleneck_stage": 3,
    "bottleneck_label": "3_SECONDARY_RELIEF_CRAFT",
    "top_3_defects_of_winner_vs_target": [
        "Barrel stained-glass panes: facets could use slightly stronger multi-depth plate stepping.",
        "Trefoil medallion & bezel ring: trefoil could use slightly crisper raised inner lip around smooth dish.",
        "Twin-chevron filigree, cowl rear overhang & grip pommel: minor contour refinement opportunities.",
    ],
}

pro_verdict = {
    "winner": "B",
    "margin": "CLEAR",
    "scores": {"A": 7.1, "B": 7.8},
    "why_winner_won": "Option B exhibits markedly deeper, crisper sculpted relief and groove contrast across all four panels: trefoil drum bezel rings and perimeter pop in far clearer relief, twin-chevron filigree is sharply legible, dorsal cowl undercut beak casts a deeper crisp step, grip lattice and bell pommel crease are significantly better defined, and barrel stained-glass V-grooves hold crisp hard-surface readability that will survive sanding, primer, and paint on a physical cosplay print.",
    "winner_bottleneck_stage": 3,
    "bottleneck_label": "3_SECONDARY_RELIEF_CRAFT",
    "top_3_defects_of_winner_vs_target": [
        "Trefoil drum medallion & bezel: slightly softer plush domed clover vs crisp recessed trenches.",
        "Barrel stained-glass facets & twin-chevron filigree: subtle crowned facets vs deep crisp V-grooves.",
        "Trigger guard/blade & grip/pommel contour: minor silhouette micro-slivers at trigger apex and pommel toe.",
    ],
}

res = sess.record_duel_decision(
    round_id="R05",
    challenger_metrics=m5,
    champion_metrics=m2,
    blind_key=blind_key,
    flash_verdict=flash_verdict,
    pro_verdict=pro_verdict,
    hypothesis="Fix CrossSection CCW polygon winding so bold 3D beveled twin-chevron gothic crown emblem and 3 broad stepped barrel stained-glass jewel facets materialize cleanly, paired with plump 5-step domed 3-lobed trefoil medallion (zero center pinhole), organic top-3/4 dorsal cowl, and exact blueprint-locked trigger guard + bell pommel.",
    technique="v5_ccw_fixed_bold_twin_chevron_faceted_panes_domed_trefoil_organic_cowl",
    challenger_id="R05",
    champion_id="R02",
)
print("D04 GATE DECISION:", json.dumps(res["gate"], indent=2))
