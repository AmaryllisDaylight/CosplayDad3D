#!/usr/bin/env python3
"""Record D02 (R02 vs R03) dual-tier blind verdict via AutoLabSession fail-closed gate."""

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
m3 = json.loads((sess.round_dir("R03") / "metrics.json").read_text(encoding="utf-8"))
blind_key = json.loads((session_dir / "02_Blind_Judge" / "D02_R02_vs_R03_blind_key.json").read_text(encoding="utf-8"))
print("Blind Key:", json.dumps(blind_key, indent=2))

flash_verdict = {
    "winner": "A",
    "margin": "SLIGHT",
    "scores": {"A": 7.8, "B": 7.4},
    "why_winner_won": "Option A holds a slight edge in silhouette fidelity and grip/cowl continuity: in the mass-diff overlay, A has noticeably less under-mass at the dorsal-cowl-to-grip neck hollow behind the drum and avoids B's under-mass sliver along the outer heel of the pommel, giving A a fuller, cleaner grip-to-pommel flare and tighter cowl-edge alignment along the upper barrel.",
    "winner_bottleneck_stage": 3,
    "bottleneck_label": "3_SECONDARY_RELIEF_CRAFT",
    "top_3_defects_of_winner_vs_target": [
        "Dorsal cowl front termination and side transition: reads as a slightly thick boxy saddle plate with a blunt stepped front lip rather than the target's sleek sharply chamfered armor sleeve.",
        "Stained-glass paneling and double-V filigree crispness: panel seams and nested inner V-chevron are slightly soft/pinched compared to the target's crisp geometric inlay channels and bold faceted bevels.",
        "Trigger guard protrusion, pommel bottom contour, and trefoil relief depth: trigger guard forward-bottom corner and pommel bottom face slightly protrude/miss target contour and trefoil lobes sit slightly tighter with heavier ring shadows.",
    ],
}

pro_verdict = {
    "winner": "TIE",
    "margin": "NONE",
    "scores": {"A": 7.6, "B": 7.6},
    "why_winner_won": "Option A and Option B are visually indistinguishable across all four matte-clay panels and the silhouette mass-diff overlay. Both match the target macro silhouette exceptionally well (vast majority solid green, open angular trigger guard void, curved trigger blade, clean stepped muzzle flanges, crisp drum crescent separations, and smooth trefoil center).",
    "winner_bottleneck_stage": 3,
    "bottleneck_label": "3_SECONDARY_RELIEF_CRAFT",
    "top_3_defects_of_winner_vs_target": [
        "Mid-rear barrel double-V zigzag filigree: motif is visibly more compact, busy with tighter thin double-lines, and shallower in sculptural relief compared to the target's bold, wide, proud chevron/diamond emblem with clean open triangular recesses flanking it.",
        "Barrel/grip stained-glass paneling and dorsal cowl saddle transition: stained-glass panels read flatter with thinner incised/narrow-ridge seams instead of broad crisply beveled facets; in top 3/4 the dorsal cowl reads slightly slab-like with a stiffer stepped flank transition instead of a sweeping organic hood curve tapering sharply into the overhanging rear beak.",
        "Trefoil bezel styling, trigger guard frame & flared bell pommel finish: while the trefoil center is cleanly smooth, its 3 gothic lobes read thinner/more wire-like nested inside an extra concentric thin ring instead of the target's plump heavily beveled trefoil seated in one broad concave dish; trigger guard lower edge and pommel heel/toe show minor mass-diff slivers.",
    ],
}

res = sess.record_duel_decision(
    round_id="R03",
    challenger_metrics=m3,
    champion_metrics=m2,
    blind_key=blind_key,
    flash_verdict=flash_verdict,
    pro_verdict=pro_verdict,
    hypothesis="Close trefoil center pinhole, widen trefoil/slim outer bezel, add jewel-beveled raised stained-glass shoulders + deep V-grooves, smooth cowl ramp-in, deepen cowl beak undercut, align trigger guard & grip backstrap heel.",
    technique="v3_jewel_bevel_panes_closed_trefoil_aligned_void_and_pommel",
    challenger_id="R03",
    champion_id="R02",
)
print("D02 GATE DECISION:", json.dumps(res["gate"], indent=2))
