#!/usr/bin/env python3
"""
Compose un-anchored Weta Workshop Confirmation Plates (with 4A/4B/4C/4D technical callouts
and dashed explosion vectors) + shuffled Blind Dual-State A/B comparison sheets.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

THIS_DIR = Path(__file__).resolve().parent
if str(THIS_DIR) not in sys.path:
    sys.path.insert(0, str(THIS_DIR))

from cosplaydad.config import find_drive_root
import mech_judge as mj
import mech_render as mr

SUITE_ROOT = find_drive_root() / "06_Parametric_Suites" / "16_AutoLab_V4_Mechanisms"

PLATE_CFG = {
    "M1_Lantern": {
        "concept": "M1_Lantern_concept.jpg",
        "champion": "R30",
        "legend_pin_label": "PIN/PUCK",
        "detail_caption": "C. 3.5x 45-DEG CONICAL PIP HINGE",
        "detail_caption_2": "D. C-FLEX LATCH",
        "detail_caption_3": "E. BAYONET L-SLOT",
        "spec_badge_4b": "1.64mm GLASS · 45-DEG CONE BAFFLE · VENTS",
        "spec_badge_4c": "4.4mm PIN · 2.5mm WALL · 0.44mm NORMAL GAP",
        "spec_badge_4d": "1.6mm TAPERED BEAM · 0.45mm GAP",
        "spec_badge_4e": "4-LUG 30-DEG TWIST · PUCK BAY",
        "print_dir_4c": True,
        "axes_4a": [
            (0.555, 0.14, 0.555, 0.25),
            (0.370, 0.54, 0.495, 0.54),
            (0.555, 0.78, 0.555, 0.87),
            (0.450, 0.56, 0.525, 0.52),
            (0.450, 0.62, 0.450, 0.76),
        ],
        "callouts_4a": [
            (0.565, 0.08, 0.72, 0.08, "1. BAIL"),
            (0.382, 0.56, 0.18, 0.28, "2. DOOR"),
            (0.578, 0.54, 0.80, 0.34, "3. LATCH"),
            (0.452, 0.56, 0.20, 0.72, "4. BIRDCAGE"),
            (0.452, 0.79, 0.22, 0.88, "5. FLUTED CHIMNEY"),
            (0.562, 0.88, 0.78, 0.88, "6. BAYONET CAP & PUCK"),
        ],
        "callouts_4b": [
            (0.50, 0.11, 0.24, 0.11, "0.48mm BAIL GAP"),
            (0.50, 0.40, 0.22, 0.38, "45-DEG BAFFLE"),
            (0.50, 0.66, 0.20, 0.66, "1.64mm GLASS"),
            (0.62, 0.87, 0.78, 0.88, "BAYONET L-SLOT"),
        ],
        "callouts_4c": [
            (0.45, 0.30, 0.76, 0.24, "45-DEG CONE"),
            (0.45, 0.50, 0.78, 0.50, "0.44mm NORMAL"),
            (0.40, 0.72, 0.76, 0.76, "45-DEG GUSSET"),
        ],
        "callouts_4d": [
            (0.62, 0.56, 0.78, 0.24, "RED PIER"),
            (0.48, 0.52, 0.24, 0.78, "FILLET FLEX"),
            (0.36, 0.38, 0.24, 0.22, "KEEPER"),
        ],
        "callouts_4e": [
            (0.74, 0.50, 0.76, 0.20, "4x L-SLOTS"),
            (0.50, 0.50, 0.26, 0.80, "38mm PUCK"),
        ],
    },
    "M2_Astrolabe": {
        "concept": "M2_Astrolabe_concept.jpg",
        "champion": "R31",
        "legend_pin_label": "PIN/JEWEL",
        "detail_caption": "C. 3.5x COMPLETE CROWN -> BEVEL -> PLANETARY TRAIN",
        "detail_caption_2": "D. 6-SIDED HEX",
        "detail_caption_3": "E. SHOULDER TRUNNION",
        "spec_badge_4b": "4-COLOR KEY · CAPTIVE LOCKNUT · ARBOR",
        "spec_badge_4c": "BEVEL -> TRANSFER -> SUN · 8-THD SCREW",
        "spec_badge_4d": "4.1mm HEX · 0.14mm/SIDE",
        "spec_badge_4e": "SHOULDER SCREW · 0.15mm",
        "print_dir_4c": False,
        "axes_4a": [
            (0.485, 0.79, 0.485, 0.71),
            (0.38, 0.36, 0.66, 0.60),
            (0.50, 0.32, 0.50, 0.11),
        ],
        "callouts_4a": [
            (0.485, 0.87, 0.24, 0.88, "1. STATIC BASE"),
            (0.435, 0.62, 0.20, 0.64, "2. SWIVEL YOKE"),
            (0.355, 0.34, 0.16, 0.22, "3. BOLTED DOME"),
            (0.515, 0.11, 0.72, 0.12, "4. WINDING CROWN"),
            (0.565, 0.49, 0.80, 0.40, "5. PLANETARY"),
            (0.645, 0.58, 0.80, 0.80, "6. RETE & HANDS"),
        ],
        "callouts_4b": [
            (0.84, 0.22, 0.72, 0.10, "TRUNNION BUSH"),
            (0.77, 0.49, 0.78, 0.62, "TEAL DOME SEAM"),
            (0.50, 0.58, 0.20, 0.56, "COAXIAL ARBOR"),
            (0.50, 0.88, 0.76, 0.88, "CAPTIVE LOCKNUT"),
        ],
        "callouts_4c": [
            (0.26, 0.50, 0.20, 0.18, "TRANSFER GEAR"),
            (0.56, 0.52, 0.56, 0.18, "BRONZE BUSH"),
            (0.82, 0.48, 0.80, 0.82, "8-THD SCREW"),
        ],
        "callouts_4d": [
            (0.50, 0.50, 0.26, 0.20, "4.1mm HEX"),
            (0.56, 0.50, 0.74, 0.80, "0.14mm/SIDE"),
        ],
        "callouts_4e": [
            (0.58, 0.50, 0.72, 0.20, "SHOULDER BOLT"),
            (0.46, 0.54, 0.28, 0.80, "BRONZE BUSH"),
        ],
    },
    "M3_Gauntlet": {
        "concept": "M3_Gauntlet_concept.jpg",
        "champion": "R31",
        "legend_pin_label": "PIN/RIVET",
        "detail_caption": "C. 3.5x CURLED FINGER JOINTS & 3x ANCHORED TETHERS",
        "detail_caption_2": "D. BILATERAL M2",
        "detail_caption_3": "E. DORSAL ALMAIN PLAN",
        "spec_badge_4b": "CLAMSHELL BUCKLE · ALMAIN · 3x TETHERS",
        "spec_badge_4c": "TELESCOPIC HOOD · 3x ELASTIC TETHERS",
        "spec_badge_4d": "U-ARCH LUMEN · THREADED M2",
        "spec_badge_4e": "5.4mm OBLONG SLOTS · 0.42mm",
        "print_dir_4c": False,
        "axes_4a": [
            (0.78, 0.24, 0.18, 0.60),
            (0.54, 0.42, 0.54, 0.68),
            (0.45, 0.46, 0.48, 0.78),
        ],
        "callouts_4a": [
            (0.79, 0.22, 0.88, 0.12, "1. STATIC CUFF"),
            (0.62, 0.30, 0.60, 0.12, "2. WRIST LAMES"),
            (0.48, 0.36, 0.38, 0.16, "3. GADLINGS"),
            (0.24, 0.56, 0.12, 0.34, "4. 4 FINGERS"),
            (0.56, 0.64, 0.82, 0.82, "5. 2.2mm LINER"),
            (0.48, 0.78, 0.16, 0.84, "6. THUMB + CMC"),
        ],
        "callouts_4b": [
            (0.32, 0.68, 0.24, 0.82, "CLAMSHELL BUCKLE"),
            (0.56, 0.44, 0.62, 0.20, "ALMAIN STRAP"),
            (0.44, 0.56, 0.24, 0.22, "CUFF WELT"),
            (0.84, 0.58, 0.78, 0.82, "3x TETHERS"),
        ],
        "callouts_4c": [
            (0.46, 0.28, 0.22, 0.18, "MCP 1.80mm WALL"),
            (0.66, 0.48, 0.24, 0.48, "PIP 0.40mm GAP"),
            (0.72, 0.72, 0.26, 0.78, "RIVETED TETHERS"),
        ],
        "callouts_4d": [
            (0.50, 0.56, 0.50, 0.18, "OPEN U-ARCH LUMEN"),
            (0.22, 0.74, 0.24, 0.82, "M2+NUT TRAP"),
            (0.78, 0.74, 0.76, 0.82, "0.40mm GAP"),
        ],
        "callouts_4e": [
            (0.50, 0.46, 0.28, 0.20, "5.4mm SLOT"),
            (0.54, 0.62, 0.74, 0.80, "BURR RIVET"),
        ],
    },
}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--round", required=True)
    ap.add_argument("--props", nargs="*", default=["M1_Lantern", "M2_Astrolabe", "M3_Gauntlet"])
    ap.add_argument("--seed", type=int, default=2828)
    args = ap.parse_args()

    out_dir = SUITE_ROOT / "03_Blind_Judge"
    out_dir.mkdir(parents=True, exist_ok=True)

    for idx, pid in enumerate(args.props):
        cfg = PLATE_CFG[pid]
        tag = f"{pid}_{args.round}"
        ren_dir = SUITE_ROOT / "01_Renders" / tag
        cut_dir = SUITE_ROOT / "04_Cutaways"
        concept = SUITE_ROOT / "00_Concepts" / cfg["concept"]

        plate_out = out_dir / f"{tag}_confirmation_plate.jpg"
        mr.compose_confirmation_plate(
            concept_img=concept,
            hero_img=ren_dir / f"{tag}_p2_open_hero.png",
            clay_img=ren_dir / f"{tag}_p3_open_clay.png",
            cutaway_img=ren_dir / f"{tag}_p4_exploded_clay.png",
            out_path=plate_out,
            title=f"WETA WORKSHOP MUSEUM & KINEMATIC VERIFICATION PLATE ({pid})",
            sub_note="Un-anchored audit: Target Concept | Open Hero | Honest Matte Clay | Exploded + Multi-Plane Orthogonal Cutaways",
            inset_cutaway_img=cut_dir / f"{tag}_cutaway_macro.png",
            detail_cutaway_img=cut_dir / f"{tag}_cutaway_detail.png",
            detail_cutaway_img_2=cut_dir / f"{tag}_cutaway_detail_2.png",
            detail_cutaway_img_3=cut_dir / f"{tag}_cutaway_detail_3.png",
            detail_caption=cfg["detail_caption"],
            detail_caption_2=cfg["detail_caption_2"],
            detail_caption_3=cfg.get("detail_caption_3", "E. TERTIARY MACRO"),
            spec_badge_4b=cfg["spec_badge_4b"],
            spec_badge_4c=cfg["spec_badge_4c"],
            spec_badge_4d=cfg["spec_badge_4d"],
            spec_badge_4e=cfg.get("spec_badge_4e", ""),
            axes_4a=cfg["axes_4a"],
            callouts_4a=cfg["callouts_4a"],
            callouts_4b=cfg["callouts_4b"],
            callouts_4c=cfg["callouts_4c"],
            callouts_4d=cfg["callouts_4d"],
            callouts_4e=cfg.get("callouts_4e"),
            print_dir_4c=cfg["print_dir_4c"],
            legend_pin_label=cfg.get("legend_pin_label", "PIN/JEWEL"),
        )
        print(f"[PLATE] {plate_out}")

        champ = cfg["champion"]
        champ_sheet = SUITE_ROOT / "01_Renders" / f"{pid}_{champ}" / f"{pid}_{champ}_audit_4panel.jpg"
        cand_sheet = ren_dir / f"{tag}_audit_4panel.jpg"
        if champ_sheet.is_file() and cand_sheet.is_file():
            ab_out = out_dir / f"{pid}_blind_ab_{args.round}_vs_{champ}.jpg"
            key_out = out_dir / f"{pid}_blind_ab_{args.round}_vs_{champ}_KEY.json"
            key = mj.compose_blind_dualstate_ab(
                candidates={args.round: {"audit_sheet": cand_sheet}, champ: {"audit_sheet": champ_sheet}},
                target_concept_img=concept,
                out_path=ab_out,
                seed=args.seed + idx * 17,
                key_out_path=key_out,
            )
            print(f"[AB] {ab_out} | map={key['options']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
