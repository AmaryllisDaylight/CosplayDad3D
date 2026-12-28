#!/usr/bin/env python3
"""Record D03 (R02 vs R04) dual-tier blind verdict via AutoLabSession fail-closed gate."""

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
m4 = json.loads((sess.round_dir("R04") / "metrics.json").read_text(encoding="utf-8"))
blind_key = json.loads((session_dir / "02_Blind_Judge" / "D03_R02_vs_R04_blind_key.json").read_text(encoding="utf-8"))
print("Blind Key:", json.dumps(blind_key, indent=2))

flash_verdict = {
    "winner": "B",
    "margin": "SLIGHT",
    "scores": {"A": 7.8, "B": 8.2},
    "why_winner_won": "Option B tracks the Target Concept silhouette more tightly in the mass-diff overlay—showing less blue excess along the upper dorsal cowl spine and less red underfill at the grip pommel tip and barrel underside; its dorsal cowl tapers more sleekly toward the rear spur above the trefoil drum and transitions more cleanly into the barrel flanks.",
    "winner_bottleneck_stage": 3,
    "bottleneck_label": "3_SECONDARY_RELIEF_CRAFT",
    "top_3_defects_of_winner_vs_target": [
        "Trigger guard & trigger blade: forward/lower strut is slightly underfilled relative to target with softer outer bevels, and trigger blade is slightly stubbier.",
        "Grip pommel flare & stained-glass grip ribs: pommel cap is slightly under-flared at bottom-back tip and lacks deeper stepped collar transition.",
        "Muzzle collar steps & dorsal cowl skirt undercut: stepped muzzle bands and cowl rear beak undercut could be deeper and sharper.",
    ],
}

pro_verdict = {
    "winner": "TIE",
    "margin": "NONE",
    "scores": {"A": 7.6, "B": 7.6},
    "why_winner_won": "No reliable sculptural or silhouette difference is distinguishable between Option A and Option B at this comparison sheet's resolution. Both achieve strong Stage 1 silhouette and Stage 2 void fidelity while sharing Stage 3 secondary relief craft gaps versus the Target Concept.",
    "winner_bottleneck_stage": 3,
    "bottleneck_label": "3_SECONDARY_RELIEF_CRAFT",
    "top_3_defects_of_winner_vs_target": [
        "Trefoil medallion & concave dish: 3-lobed gothic trefoil reads flatter/more dark-outlined than plump pillowy domed lobes in a deep smooth concave bowl.",
        "Barrel/grip stained-glass paneling & twin-chevron filigree: stained-glass dividers read as thinner etched V-grooves instead of broad proud beveled strapwork ribbons.",
        "Dorsal cowl saddle transition, rear beak & grip/pommel/trigger refinement: slightly abrupt front U-lip, minor red backstrap crescent, slightly understated front pommel flare.",
    ],
}

res = sess.record_duel_decision(
    round_id="R04",
    challenger_metrics=m4,
    champion_metrics=m2,
    blind_key=blind_key,
    flash_verdict=flash_verdict,
    pro_verdict=pro_verdict,
    hypothesis="Sculpt plump 5-step domed 3-lobed gothic trefoil in one broad concave dish (zero extra wire rings), clean bold 2D-to-3D beveled twin-chevron gothic crown plate, broad faceted stained-glass panes, organic cylindrical-hugging top-3/4 dorsal cowl, and exact blueprint-locked trigger guard + bell pommel.",
    technique="v4_domed_trefoil_bold_twin_chevron_faceted_panes_organic_cowl",
    challenger_id="R04",
    champion_id="R02",
)
print("D03 GATE DECISION:", json.dumps(res["gate"], indent=2))
