#!/usr/bin/env python3
"""Record D01 (R01 vs R02) dual-tier blind verdict via AutoLabSession fail-closed gate."""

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

m1 = json.loads((sess.round_dir("R01") / "metrics.json").read_text(encoding="utf-8"))
m2 = json.loads((sess.round_dir("R02") / "metrics.json").read_text(encoding="utf-8"))
blind_key = json.loads((session_dir / "02_Blind_Judge" / "D01_R01_vs_R02_blind_key.json").read_text(encoding="utf-8"))
print("Blind Key:", json.dumps(blind_key, indent=2))

flash_verdict = {
    "winner": "TIE",
    "margin": "NONE",
    "scores": {"A": 8.4, "B": 8.4},
    "why_winner_won": "Option A and Option B are visually indistinguishable across all four clay render views and show identical silhouette mass-diff overlays, achieving strong macro fidelity, a clean symmetrical dorsal cowl, legible stained-glass barrel/grip ribs, and a cleanly defined trefoil medallion.",
    "winner_bottleneck_stage": 3,
    "bottleneck_label": "3_SECONDARY_RELIEF_CRAFT",
    "top_3_defects_of_winner_vs_target": [
        "Trefoil medallion & barrel diamond crest: relief bevels and the three inner trefoil lobe cusps are slightly softer and more rounded than the crisp hard-surface chamfers in the Target Concept.",
        "Trigger guard & trigger profile: the trigger guard loop is slightly thicker and less angular at its lower-front apex compared to the sleeker, faceted Target Concept guard.",
        "Grip pommel heel & dorsal/backstrap arc: the pommel bottom edge underfills the Target Concept's lower heel flare, while the outer arc behind the drum/below the dorsal cowl fin slightly overfills.",
    ],
}

pro_verdict = {
    "winner": "A",
    "margin": "CLEAR",
    "scores": {"A": 7.8, "B": 7.1},
    "why_winner_won": "Option A consistently delivers crisper hard-surface bevels, deeper recessed relief, and sharper panel separation across every view: in top 3/4 dorsal cowl, Option A retains a clearly stepped front cowl lip behind the muzzle collar, distinct raised side border edges, and a sharp rear triangular saddle transition where Option B looks softened and blunted; in macro, Option A's trefoil double-rim and concentric drum grooves, double-V zigzag crevices, overhanging cowl beak edge, lower receiver lip, and curved grip seams are all sharper and deeper.",
    "winner_bottleneck_stage": 3,
    "bottleneck_label": "3_SECONDARY_RELIEF_CRAFT",
    "top_3_defects_of_winner_vs_target": [
        "Double-V zigzag filigree and dorsal cowl rear transition: compared to the target's bold, proud interwoven chevron ribbon bars framed cleanly inside an arched cowl border terminating in a slender, sharply undercut rear beak above the drum, Option A's double-V bars are narrower/shallower, the rear cowl beak/upper spine is slightly thicker and tighter against the drum (blue dorsal excess around 28-35%), and the top-3/4 cowl saddle transition reads slightly abrupt and slab-like.",
        "Trefoil drum proportions and trigger guard/blade craft: versus the target's fuller, sleek gothic trefoil nested inside a deep dark crescent undercut trench, Option A's circular outer bezel ring looks thicker around a tighter clover cavity with heavier uniform inner rims and a shallower rear crescent separation; beneath the drum, the open polygonal trigger guard has chunkier walls and a blunter bottom elbow framing a shorter, stubbier trigger blade.",
        "Barrel/grip stained-glass relief, muzzle steps, and pommel flare: Option A's barrel and grip lines read mainly as uniform thin engraved grooves rather than the target's crisply faceted, raised-border jewel paneling; the flared muzzle bell loses some sharpness in the narrow front lip ring and stepped collar transition (red sliver ~82-85%), and the grip's inner belly curve and pommel cap are slightly under-sculpted vs the target's proud double-stepped bell pommel.",
    ],
}

res = sess.record_duel_decision(
    round_id="R02",
    challenger_metrics=m2,
    champion_metrics=m1,
    blind_key=blind_key,
    flash_verdict=flash_verdict,
    pro_verdict=pro_verdict,
    hypothesis="Replace stick-on raised wire ribs with recessed V-groove stained-glass carving, unify the swept multi-tier dorsal cowl, multi-tier bevel the 3-lobed trefoil drum, sharpen muzzle flange facets, and align the trigger guard void.",
    technique="v2_recessed_stained_glass_grooves_unified_cowl_beveled_trefoil",
    challenger_id="R02",
    champion_id="R01",
)
print("D01 GATE DECISION:", json.dumps(res["gate"], indent=2))
