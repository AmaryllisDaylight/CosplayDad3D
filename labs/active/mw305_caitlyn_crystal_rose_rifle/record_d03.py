#!/usr/bin/env python3
"""Record D03 (R03 vs R04) dual-tier blind verdict via AutoLabSession fail-closed gate."""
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

m3 = json.loads((sess.round_dir("R03") / "metrics.json").read_text(encoding="utf-8"))
m4 = json.loads((sess.round_dir("R04") / "metrics.json").read_text(encoding="utf-8"))
blind_key = json.loads((session_dir / "02_Blind_Judge" / "D03_R03_vs_R04_blind_key.json").read_text(encoding="utf-8"))
print("Blind Key D03:", json.dumps(blind_key, indent=2))

flash_verdict = {
    "winner": "A",
    "margin": "SLIGHT",
    "scores": {"A": 7.6, "B": 7.0},
    "why_winner_won": "Both candidates share virtually identical silhouettes and mass-diff overlays, but OPTION A has much cleaner, smoother sculptural clay transitions across the feather wing, 4-point star facets, and upper receiver scroll. OPTION B suffers from harsh, jagged dark crease artifacts and blotchy high-frequency gouging inside the buttstock scroll, upper crest, and feather grooves that make the surface look pitted rather than cleanly sculpted.",
    "winner_bottleneck_stage": 3,
    "bottleneck_label": "3_RELIEF_DEPTH",
    "top_3_defects_of_winner_vs_target": [
        "In Panel 4 (Top/Edge-On Profile) and Panel 2 (3/4 Hero), the rifle reads overly slab-like/bas-relief in thickness transitions, lacking a crisply cylindrical barrel distinct from a fuller 3D contoured receiver and buttstock.",
        "The carved filigree inlay on the buttstock, upper crest scroll overlaps, and individual feather vane undercuts in Option A are shallower and softer than the crisp, deeply stepped layers in the Target Concept.",
        "Micro-sculptural crispness falls off at the muzzle ornament, barrel collar rings, and the delicate star suspension bridge/ring edge, which appear slightly blunted and thick compared to the sharp metalwork in the Target Concept.",
    ],
}

pro_verdict = {
    "winner": "B",
    "margin": "DECISIVE",
    "scores": {"A": 6.9, "B": 7.5},
    "why_winner_won": "While OPTION A and OPTION B share a nearly identical, high-accuracy outer silhouette and void map (nearly all green in the mass diff), OPTION B delivers dramatically deeper, crisper sculpted relief across the sweeping feather wing, crescent star frame, buttstock scrollwork, and diagonal barrel wraps in the side, 3/4 raking, and macro clay views. OPTION A looks noticeably flatter, softer, and more washed-out, losing clear barb and scrollwork separation at hero viewing distances.",
    "winner_bottleneck_stage": 3,
    "bottleneck_label": "3_RELIEF_DEPTH",
    "top_3_defects_of_winner_vs_target": [
        "Relief carving reads as narrow dark engraved trenches traced from 2D shading (notably on the buttstock left heel, upper receiver neck, and forward barrel wraps) rather than true stepped, overlapping shingled 3D feather blades and broad recessed metallic pockets with clean machined bevels.",
        "Top/edge-on profile [4] reads as a relatively flat, undulating bas-relief slab across the stock, receiver, and wing without outward-flaring layered wing volume or a crisp, smoothly cylindrical sniper barrel transitioning cleanly from a deeply contoured 3D receiver.",
        "Inside the circular cutout, the star lacks the target's razor-sharp faceted 8-point jewel crispness and is spanned by a noticeably thick rigid vertical bridge strut connecting top to bottom instead of delicate minimal suspension, while the barrel muzzle finial collar and tip appear softened and blunted.",
    ],
}

res = sess.record_duel_decision(
    round_id="R04",
    challenger_metrics=m4,
    champion_metrics=m3,
    blind_key=blind_key,
    flash_verdict=flash_verdict,
    pro_verdict=pro_verdict,
    hypothesis="Remove 306k decimation cap (593k tris), dial down trench damping (0.54) and blend macro relief (0.44) for smoother overlapping feathers while refining top barrel edge and full star tips.",
    technique="undecimated_593k_smooth_proud_relief_and_calibrated_barrel",
    challenger_id="R04",
    champion_id="R03",
)
print("D03 GATE DECISION:", json.dumps(res["gate"], indent=2))
print("ACTIVE CHAMPION:", json.dumps(sess.get_champion(), indent=2))
