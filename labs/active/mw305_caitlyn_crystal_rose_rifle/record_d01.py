#!/usr/bin/env python3
"""Record D01 (R01 vs R02) dual-tier blind verdict via AutoLabSession fail-closed gate."""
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
m2 = json.loads((sess.round_dir("R02") / "metrics.json").read_text(encoding="utf-8"))
blind_key = json.loads((session_dir / "02_Blind_Judge" / "D01_R01_vs_R02_blind_key.json").read_text(encoding="utf-8"))
print("Blind Key:", json.dumps(blind_key, indent=2))

flash_verdict = {
    "winner": "B",
    "margin": "SLIGHT",
    "scores": {"A": 7.8, "B": 8.0},
    "why_winner_won": "OPTION B wins slightly because it delivers visibly deeper, crisper recessed relief grooves across the buttstock scrollwork panel, circular ring bevel, swept wing feather layering, and forend wrap in both the 3/4 raking and macro clay views, whereas OPTION A looks noticeably softer and shallower in those sculptural seams despite having slightly fuller central star proportions.",
    "winner_bottleneck_stage": 4,
    "bottleneck_label": "4_MICRO_POLISH",
    "top_3_defects_of_winner_vs_target": [
        "Central 4-pointed star inside the circular receiver void is noticeably undersized (confirmed by the red deficit halo in the mass diff), with overly thin suspension struts and missing crisp faceted diamond bevels and secondary diagonal star points.",
        "Barrel and muzzle finial in the top/edge-on profile show organic clay waviness and uneven thickness transitions rather than a true, razor-straight cylindrical machined barrel with crisp muzzle collar steps.",
        "Feather tips, circular ring inner lip, and buttstock trim still exhibit soft organic mesh rounding instead of sharp collector-prop hard-surface chamfers and clean plate separation.",
    ],
}

pro_verdict = {
    "winner": "TIE",
    "margin": "NONE",
    "scores": {"A": 7.2, "B": 7.2},
    "why_winner_won": "OPTION A and OPTION B are visually indistinguishable at this inspection scale across all four matte-clay panels and the mass diff overlay: both share the exact same ~95% green side silhouette, buttstock recess, feather vane grooves, flat-ish top/edge-on thickness profile, and identical red missing-mass regions on the central star, upper crest tip, mid-barrel edge, and muzzle tip. Neither option introduces a discernible sculptural, relief-crispness, or negative-space improvement over the other.",
    "winner_bottleneck_stage": 2,
    "bottleneck_label": "2_ARCHITECTURE_VOIDS",
    "top_3_defects_of_winner_vs_target": [
        "Central star inside the circular void is severely under-built and soft (appearing as a large bright red missing-mass defect in both overlays), lacking the Target Concept's bold, faceted, razor-sharp 8-point compass star volume, crisp cardinal dagger rays, and clean floating suspension framing inside the ring void.",
        "Receiver/buttstock/barrel geometry reads too flat and pillowy in the Top/Edge-On Thickness Profile (Panel 4) and 3/4 Raking view (Panel 2), lacking the rounded cylindrical barrel volume, sculpted wrap-around receiver depth, contoured buttplate crown, and deep crisp stepped bevel walls on the upper buttstock crescent recess and circular star ring.",
        "Secondary metalwork and sharp silhouettes are muted compared to the Target Concept: overlapping feather vanes and the receiver scroll crest lack razor-sharp spine ridges and deep undercuts, the sharp upper backward-pointing crest tip shows missing mass (~39% on overlay), and the spiral forend wraps, mid-barrel accent (~52% blip), and flared muzzle ornament (~95% blip) are softened into shallow bumps.",
    ],
}

res = sess.record_duel_decision(
    round_id="R02",
    challenger_metrics=m2,
    champion_metrics=m1,
    blind_key=blind_key,
    flash_verdict=flash_verdict,
    pro_verdict=pro_verdict,
    hypothesis="Enlarge faceted 8-point star to blueprint radii and blend macro+mid standalone relief to smooth feather/scroll volumes.",
    technique="full_star_plus_soft_macro_relief",
    challenger_id="R02",
    champion_id="R01",
)
print("D01 GATE DECISION:", json.dumps(res["gate"], indent=2))
