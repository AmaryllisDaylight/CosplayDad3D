#!/usr/bin/env python3
"""Record D02 (R01 vs R03) dual-tier blind verdict via AutoLabSession fail-closed gate."""
import json
from pathlib import Path
from cosplaydad.config import find_drive_root
from cosplaydad.labs.autolab import AutoLabSession

drive = Path(find_drive_root())
session_dir = drive / "05_Concept_Vault_And_Lookbooks" / "MW_305_Caitlyn_Rifle_AutoLab"
concept_vert = session_dir / "00_MW305_Concept_Vertical_MainBody.png"

sess = AutoLabSession(
    session_dir=session_dir,
    asset_id="MW_305_Caitlyn_Crystal_Rose_Rifle",
    concept_img=concept_vert,
    domain="weapon",
    target_height_mm=1320.0,
)

m1 = json.loads((sess.round_dir("R01") / "metrics.json").read_text(encoding="utf-8"))
m3 = json.loads((sess.round_dir("R03") / "metrics.json").read_text(encoding="utf-8"))
blind_key = json.loads((session_dir / "02_Blind_Judge" / "D02_R01_vs_R03_blind_key.json").read_text(encoding="utf-8"))
print("Blind Key D02:", json.dumps(blind_key, indent=2))

flash_verdict = {
    "winner": "B",
    "margin": "DECISIVE",
    "scores": {"A": 7.3, "B": 8.2},
    "why_winner_won": "Option B delivers dramatically crisper, deeper sculptural relief across the sweeping wing feathers, buttstock scroll, and fore-end wrap in both the raking hero and macro clay views, whereas Option A looks noticeably softer and washed out. Option B also reproduces the central 4-point star inside the circular cutout with fuller proportions and much less missing red mass in the diff overlay than Option A's pinched, undersized star.",
    "winner_bottleneck_stage": 4,
    "bottleneck_label": "4_MICRO_POLISH",
    "top_3_defects_of_winner_vs_target": [
        "Central 4-point star inside the circular cutout still shows missing outer ray mass (red tips in diff overlay) and lacks the razor-sharp faceted diamond bevels and ultra-clean vertical/horizontal needle struts of the Target Concept.",
        "Sweeping lower wing feather tips and buttstock scroll ridges remain slightly rounded in clay rather than terminating in the crisp, chiseled hard-surface metalwork blades seen in the Target Concept.",
        "Muzzle finial, barrel collar transitions, and fine fore-end filigree crevices lack final micro-bevel sharpness and edge contrast in the side and top/edge-on profiles.",
    ],
}

pro_verdict = {
    "winner": "B",
    "margin": "DECISIVE",
    "scores": {"A": 6.3, "B": 7.1},
    "why_winner_won": "Option B decisively fixes Option A's glaring missing-mass failure at the hero focal point, replacing A's starved, hairline-strutted central star (large red star error in the mass diff) with a bold 4-pointed star that matches the Target Concept almost entirely in green. Option B also delivers much stronger, higher-contrast sculptural relief depth across the wing feathers, buttstock border, upper crest, and forward shroud sweeps, whereas Option A looks pale, shallow, and washed-out in matte clay.",
    "winner_bottleneck_stage": 3,
    "bottleneck_label": "3_RELIEF_DEPTH",
    "top_3_defects_of_winner_vs_target": [
        "Harsh, dark, jagged trench-like incised grooves on the feather wing plumes, forward shroud lines, buttstock trim, and upper crest instead of the Target Concept's clean, smoothly overlapping sculpted feather blades and crisp beveled metalwork planes.",
        "Central 4-pointed star, surrounding ring bezel, and flared muzzle ornament lack razor-sharp faceted 3D geometry and stepped inner rims (leaving slight red edge deficits around the star tips and crest/muzzle edges, plus slightly pinched struts rather than crisp diamond-tapered bridges and diagonal micro-spurs).",
        "Edge-on top profile ([BR]) and 3/4 raking view ([TR]) still read as a relatively thin, slab-like bas-relief extrusion lacking full-round 3D volumetric taper, undercut layered feather fan-out, and a cleanly contoured cylindrical barrel collar (with a continuous hairline red deficit along the top edge of the barrel in the mass diff).",
    ],
}

res = sess.record_duel_decision(
    round_id="R03",
    challenger_metrics=m3,
    champion_metrics=m1,
    blind_key=blind_key,
    flash_verdict=flash_verdict,
    pro_verdict=pro_verdict,
    hypothesis="Add post-remesh machined 72-seg cylindrical barrel + chamfered collar rings, 30% bolder 3D girth, protected wing-root void + 2-tier 8-pt faceted star + dorsal star jewel, and 10.8 mm chiseled stepped relief.",
    technique="machined_barrel_collars_bold_girth_2tier_star_chiseled_relief",
    challenger_id="R03",
    champion_id="R01",
)
print("D02 GATE DECISION:", json.dumps(res["gate"], indent=2))
