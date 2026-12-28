#!/usr/bin/env python3
"""Record D04 (split) and D05 (Unanimous KEEP for V2_R04!) in AutoLabSession ledger."""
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

m_r03 = json.loads((sess.round_dir("R03") / "metrics.json").read_text(encoding="utf-8"))
m_v3 = json.loads((sess.round_dir("V2_R03") / "metrics.json").read_text(encoding="utf-8"))
m_v4 = json.loads((sess.round_dir("V2_R04") / "metrics.json").read_text(encoding="utf-8"))

# Record D04 (V2_R03 vs R03: Split)
key_d04 = json.loads((session_dir / "02_Blind_Judge" / "D04_V8_R03_vs_Analytical_V2_R03_blind_key.json").read_text(encoding="utf-8"))
res_d04 = sess.record_duel_decision(
    round_id="V2_R03",
    challenger_metrics=m_v3,
    champion_metrics=m_r03,
    blind_key=key_d04,
    flash_verdict={
        "winner": "A", "margin": "DECISIVE", "scores": {"A": 7.0, "B": 5.8},
        "why_winner_won": "Option A delivers clean smooth 3D hard-surface barrel, beveled star/ring and genuine layered 3D feather blades vs B's lumpy melted bas-relief.",
        "winner_bottleneck_stage": 3, "bottleneck_label": "3_RELIEF_DEPTH",
        "top_3_defects_of_winner_vs_target": ["Missing raised filigree tendrils", "Barrel offset & crest height", "Inner ring void drift"],
    },
    pro_verdict={
        "winner": "B", "margin": "SLIGHT", "scores": {"A": 6.8, "B": 7.5},
        "why_winner_won": "Option B holds tighter 2D silhouette while A has markedly cleaner 3D hard-surface hygiene.",
        "winner_bottleneck_stage": 3, "bottleneck_label": "3_RELIEF_DEPTH",
        "top_3_defects_of_winner_vs_target": ["Crinkly bas-relief crevices", "Mushy star bevels", "Incised stock scrollwork"],
    },
    hypothesis="Replace 2.5D bas-relief extrusion with 100% pure analytical 3D swept-spline CAD across 7 true color layers.",
    technique="pure_analytical_3d_swept_spline_cad",
    challenger_id="V2_R03",
    champion_id="R03",
)
print("D04 GATE:", res_d04["gate"]["decision"], res_d04["gate"]["consensus"])

# Record D05 (V2_R04 vs R03: Unanimous Dual-Tier KEEP!)
key_d05 = json.loads((session_dir / "02_Blind_Judge" / "D05_V8_R03_vs_Analytical_V2_R04_blind_key.json").read_text(encoding="utf-8"))
print("D05 Key:", key_d05["options"])
res_d05 = sess.record_duel_decision(
    round_id="V2_R04",
    challenger_metrics=m_v4,
    champion_metrics=m_r03,
    blind_key=key_d05,
    flash_verdict={
        "winner": "A", "margin": "SLIGHT", "scores": {"A": 6.8, "B": 6.1},
        "why_winner_won": "Option A delivers clean smooth 3D hard-surface bevels, crisp faceted star, layered 3D feather blades and sleek top/edge profile vs B's lumpy melted bas-relief noise.",
        "winner_bottleneck_stage": 1, "bottleneck_label": "1_SILHOUETTE_PROPORTIONS",
        "top_3_defects_of_winner_vs_target": ["Wing slightly full", "Upper ring gap", "Simplified filigree"],
    },
    pro_verdict={
        "winner": "A", "margin": "SLIGHT", "scores": {"A": 7.2, "B": 6.7},
        "why_winner_won": "Option A edges out B for collector-prop printability with smooth zero-noise 3D metalwork, razor-sharp faceted star, lofted overlapping feathers and disciplined straight barrel.",
        "winner_bottleneck_stage": 2, "bottleneck_label": "2_ARCHITECTURE_VOIDS",
        "top_3_defects_of_winner_vs_target": ["Wing fullness", "Star-ring rim drift", "Forend swirl density"],
    },
    hypothesis="Calibrate barrel axis +4 mm, raise upper gold horn, add raised bilateral gold/white S-scroll filigree & 12-blade quill-ribbed feather wing.",
    technique="pure_analytical_3d_cad_with_filigree_and_12blade_wing",
    challenger_id="V2_R04",
    champion_id="R03",
)
print("D05 GATE:", res_d05["gate"]["decision"], res_d05["gate"]["consensus"], res_d05["gate"]["reason"])
print("NEW CHAMPION:", json.dumps(sess.get_champion(), indent=2))
