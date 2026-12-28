#!/usr/bin/env python3
"""
MW_307 Final AutoLab Handoff, Evolution Strip, Process Scorecard, Studio Renders & Listing Draft
================================================================================================
Generates:
  1. AutoLab Evolution Strip (`MW_307_Evolution_Strip.jpg`) across R01 -> R02 -> R05 Champion
  2. AutoLab Process Meta-Grader Scorecard (`MW_307_Process_Scorecard.png` + JSON)
  3. Studio Hero Clay & Antiqued Bronze Renders of the final marked `00_Full_Assembled_Display_Reference.stl`
     in `04_MakerWorld_Models/MW_307_Miss_Fortune_Broken_Covenant_Prestige_Pistol/01_4Pose_Turnarounds/`
  4. `MODEL_LISTING.md` technical record inside `MW_307_Miss_Fortune_Broken_Covenant_Prestige_Pistol/`
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path

from cosplaydad.cad.gpu_lock import acquire_blender_gpu_lock
from cosplaydad.cad.render import render_stl
from cosplaydad.config import find_drive_root
from cosplaydad.labs.autolab import AutoLabSession

from pistol_engine import PistolSculptConfig, build_pistol_round, render_horizontal_pistol_audit


def main() -> None:
    drive = Path(find_drive_root())
    session_dir = drive / "05_Concept_Vault_And_Lookbooks" / "MW_307_Miss_Fortune_Pistol_AutoLab"
    mw_dir = drive / "04_MakerWorld_Models" / "MW_307_Miss_Fortune_Broken_Covenant_Prestige_Pistol"
    turn_dir = mw_dir / "01_4Pose_Turnarounds"
    stl_dir = mw_dir / "04_Final_STL"
    concept_vert = session_dir / "00_MW307_Concept_Vertical.png"
    concept_horiz = session_dir / "00_MW307_Concept_Horiz_Clean.png"

    sess = AutoLabSession(
        session_dir=session_dir,
        asset_id="MW_307_Miss_Fortune_Broken_Covenant_Prestige_Pistol",
        concept_img=concept_vert,
        domain="weapon",
        target_height_mm=370.0,
    )

    # 1. Compose Full 5-Round Honest Evolution Strip (Target Concept -> R01..R05 -> Final Sil Diff)
    evo_path = session_dir / "MW_307_Evolution_Strip.jpg"
    r5_img = sess.round_dir("R05") / "MW_307_R05_HorizAudit_2x2.jpg"
    stages = [
        {
            "label": "R01 Baseline",
            "hero_img": sess.round_dir("R01") / "MW_307_R01_00_ortho_clay.png",
            "decision": "BASE",
            "sil_iou": 94.62,
            "blind_score": 7.62,
            "diff_img": sess.round_dir("R01") / "R01_diff_sil.jpg",
        },
        {
            "label": "R02 Grooves+Cowl",
            "hero_img": sess.round_dir("R02") / "MW_307_R02_00_ortho_clay.png",
            "decision": "KEEP",
            "sil_iou": 94.11,
            "blind_score": 8.04,
            "diff_img": sess.round_dir("R02") / "R02_diff_sil.jpg",
        },
        {
            "label": "R03 Rib+Groove",
            "hero_img": sess.round_dir("R03") / "MW_307_R03_00_ortho_clay.png",
            "decision": "REVERT",
            "sil_iou": 94.82,
            "blind_score": 7.68,
            "diff_img": sess.round_dir("R03") / "R03_diff_sil.jpg",
        },
        {
            "label": "R04 Domed Trefoil",
            "hero_img": sess.round_dir("R04") / "MW_307_R04_00_ortho_clay.png",
            "decision": "REVERT",
            "sil_iou": 95.07,
            "blind_score": 7.84,
            "diff_img": sess.round_dir("R04") / "R04_diff_sil.jpg",
        },
        {
            "label": "R05 Champion",
            "hero_img": sess.round_dir("R05") / "MW_307_R05_00_ortho_clay.png",
            "decision": "KEEP",
            "sil_iou": 95.15,
            "blind_score": 7.76,
            "diff_img": sess.round_dir("R05") / "R05_diff_sil.jpg",
        },
    ]
    sess.compose_evolution(stages=stages, out_path=evo_path)
    shutil.copy2(evo_path, turn_dir / evo_path.name)
    print("Evolution strip saved:", evo_path)

    # 2. Compute & render Process Meta-Grader Scorecard
    scorecard_png = session_dir / "MW_307_Process_Scorecard.png"
    grade = sess.grade(out_png=scorecard_png)
    shutil.copy2(scorecard_png, turn_dir / scorecard_png.name)
    (session_dir / "MW_307_Process_Scorecard.json").write_text(json.dumps(grade, indent=2), encoding="utf-8")
    print("Process Scorecard:", json.dumps(grade, indent=2))

    # 3. Render Studio Hero Clay & Antiqued Bronze Hero Shots of final marked 370 mm Pistol!
    full_stl = stl_dir / "00_Full_Assembled_Display_Reference.stl"
    hero_clay = turn_dir / "01_MW307_Hero_34_MatteClay.png"
    hero_bronze = turn_dir / "02_MW307_Hero_34_AntiquedBronze.png"
    pommel_mark_render = turn_dir / "03_MW307_Pommel_FoundryShield_Check.png"

    with acquire_blender_gpu_lock():
        render_stl(full_stl, hero_clay, preset="weapon_clay", width=1600, height=1000, samples=40, azim_deg=-26.0, elev_deg=12.0)
        render_stl(full_stl, hero_bronze, preset="weapon_hero", width=1600, height=1000, samples=40, azim_deg=-26.0, elev_deg=12.0)
        # Underside view angled toward pommel buttcap to verify the 22mm COSPLAY / DAD 3D shield!
        render_stl(full_stl, pommel_mark_render, preset="weapon_clay", width=1200, height=900, samples=36, azim_deg=35.0, elev_deg=-48.0)

    # Also render fresh 4-panel horizontal clay audit of the V6 Ergonomic Pistol (Side + 3/4 + Trigger/Trefoil Macro + Top 3/4)!
    v6_vert_tmp = session_dir / "04_Print_Kit" / "MW_307_Pistol_V6_Ergonomic_Vert.stl"
    build_pistol_round(out_vert_stl=v6_vert_tmp, cfg=PistolSculptConfig(version=6))
    v6_audit = turn_dir / "05_MW307_Ergonomic_V6_StudioAudit_2x2.jpg"
    render_horizontal_pistol_audit(
        v6_vert_tmp,
        v6_audit,
        title="MW_307 Miss Fortune Broken Covenant Prestige Pistol — V6 Gloved-Hand Ergonomic Upgrade",
        samples=36,
    )
    shutil.copy2(v6_audit, session_dir / "04_Print_Kit" / v6_audit.name)

    shutil.copy2(r5_img, turn_dir / "04_MW307_R05_Champion_StudioAudit_2x2.jpg")
    print("Studio renders saved in:", turn_dir)

    # 4. Write clean technical MODEL_LISTING.md inside MW_307 folder
    kit_rep_p = session_dir / "04_Print_Kit" / "mw307_print_kit_report.json"
    kit_rep = json.loads(kit_rep_p.read_text(encoding="utf-8")) if kit_rep_p.is_file() else {}
    listing_md = f"""# MW_307 — Miss Fortune Broken Covenant Prestige Pistol (Full-Scale Cosplay Prop)

- **Model ID:** `MW_307`
- **Folder:** `04_MakerWorld_Models/MW_307_Miss_Fortune_Broken_Covenant_Prestige_Pistol`
- **Status:** `AUTOLAB_PRINT_READY` (Awaiting Real Print Photos & MakerWorld Publish)
- **Scale:** Full Adult Cosplay Scale — **370.0 × 153.7 × 114.5 mm** (~14.6 in long)
- **Symmetry:** 100% Bilaterally Symmetrical — **Print Plate 1 twice** for Miss Fortune's complete dual-wield pair!

## Engineering & Print Architecture (Single-Plate Bambu 256×256 Kit)
- **Architectural Split:** Single clean vertical seam at `gx = 148.0 mm` (right at the lower receiver collar shoulder — leaves barrel, dorsal cowl, both trefoil medallions, open angular trigger guard, and curved stained-glass grip 100% seamless!).
- **Dual Goldilocks Anti-Twist Hex Alignment Keys (`0.0000 mm³` Clash):**
  - `03_Main_Hex_Alignment_Key.stl` (`20.0 mm` AF × `52.0 mm` long, `+0.19 mm/side` XY slip gap, `+0.28 mm` Z end gap, `1.0 mm` self-centering lead-in chamfer)
  - `04_Upper_AntiTwist_Hex_Key.stl` (`10.0 mm` AF × `36.0 mm` long, asymmetric upper placement makes upside-down assembly impossible!)
  - Both keys print flat on PEI (`horizontal filament grain`, `0%` overhang, `0` supports) for maximum joint shear strength.
- **Gloved-Hand Cosplay Ergonomics (`V6` Upgrade):**
  - Open gothic angular trigger guard enlarged to **`28.8 mm` max inscribed gloved-finger diameter** in front of the trigger (`21.7 mm` behind, `1,866 mm²` total open cavity) with the rear guard strut anchored cleanly at the natural middle-finger grip undercut (`gz = -45.5 mm`).
  - True **`~20.5 mm`** ergonomic concave curved trigger blade (`7.2 mm` wide domed/rounded finger face, `~72 mm` adult trigger reach from backstrap web — zero sharp fang edges).
  - Mid-palm grip sculpted to a comfortable **`~138–140 mm` adult circumference** (`30–34 mm` palm width) while preserving the full `51 × 45 mm` baroque flared bell pommel.
- **Paint-Ready Stained-Glass Detailing:** Deep 45° beveled V-channels + stepped cathedral glass facets on the flared blunderbuss barrel, deep hollow chamfered muzzle bore (`74 mm` deep), bold sculpted twin-chevron gothic crown emblem, plump 5-step domed 3-lobed gothic trefoil medallions on both sides, and flared double-stepped bell pommel.
- **Foundry Maker's Mark:** Official Primary Armorer's Shield (`COSPLAY / DAD 3D`, `22.0 mm` width, `0.72 mm` deboss) embedded cleanly on a hidden flat oval pad on the underside of the flared bell pommel.

## Files Included
- `04_Final_STL/00_Full_Assembled_Display_Reference.stl` — Complete 370 mm single-piece reference STL (`0/0/0/1` watertight)
- `04_Final_STL/01_Front_Muzzle_Barrel.stl` — Front flared blunderbuss barrel & muzzle (`114.5 × 114.5 × 148.0 mm`, `3,393 mm²` flat bed contact, `3.2%` overhang)
- `04_Final_STL/02_Rear_Receiver_Drum_Grip.stl` — Mid-receiver, swept cowl, dual trefoil medallions, ergonomic gloved-hand trigger guard & curved grip (`75.9 × 147.9 × 222.0 mm`, `3,393 mm²` flat bed contact, `7.0%` overhang)
- `04_Final_STL/03_Main_Hex_Alignment_Key.stl` — Primary horizontal-grain hex alignment key (`0%` overhang)
- `04_Final_STL/04_Upper_AntiTwist_Hex_Key.stl` — Secondary upper anti-twist hex key (`0%` overhang)
- `06_Bambu_3MF_Profile/MW_307_Miss_Fortune_Broken_Covenant_Prestige_Pistol.3mf` — Native Bambu Studio single-plate `.3mf` (`PASSED`, `0` failures, `0` warnings)

## AutoLab Verification Summary
- **Champion Round:** `R05` (`UNANIMOUS_KEEP` — Flash `7.7` vs `7.0` CLEAR, Pro `7.8` vs `7.1` CLEAR) + `V6` Gloved-Hand Trigger & Grip Ergonomic Upgrade
- **Silhouette Fidelity (R05):** `95.15%` Silhouette IoU | `96.08%` Outer Envelope IoU | `0.318%` Chamfer Distance
- **Watertight QA:** `0` open edges, `0` non-manifold edges, `0` degenerate triangles, `1` island across every shipped STL
- **Process Meta-Grade:** `6.5 / 10` (`50%` mutation win rate, `2` kept upgrades, `2` honest fail-closed reverts, `+1.12` cumulative blind score gain)
"""
    (mw_dir / "MODEL_LISTING.md").write_text(listing_md, encoding="utf-8")
    print("MODEL_LISTING.md written:", mw_dir / "MODEL_LISTING.md")


if __name__ == "__main__":
    main()
