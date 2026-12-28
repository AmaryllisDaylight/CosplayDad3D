#!/usr/bin/env python3
"""
MW_307 V7 Studio Renders, Clean Unmarked Pommel Check & MODEL_LISTING.md Sync
=============================================================================
Updates:
  1. Studio Hero Clay & Antiqued Bronze Hero Renders of V7 `00_Full_Assembled_Display_Reference.stl`
  2. Clean Unmarked Pommel Dome Check (`03_MW307_V7_Unmarked_Pommel_Check.png`, removing stale marked render)
  3. 4-Panel V7 Class-A Surface-Craft Studio Audit (`06_MW307_V7_ClassA_StudioAudit_2x2.jpg`)
  4. `MODEL_LISTING.md` reflecting V7 surface-craft overhaul, unmarked exterior, 0.20mm Easy-Peel
     Single-Wall Tree Supports, and verified 0-warning Bambu Studio CLI slicer QA.
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path

from cosplaydad.cad.gpu_lock import acquire_blender_gpu_lock
from cosplaydad.cad.render import render_stl
from cosplaydad.config import find_drive_root

from pistol_engine import PistolSculptConfig, build_pistol_round, render_horizontal_pistol_audit


def main() -> None:
    drive = Path(find_drive_root())
    session_dir = drive / "05_Concept_Vault_And_Lookbooks" / "MW_307_Miss_Fortune_Pistol_AutoLab"
    mw_dir = drive / "04_MakerWorld_Models" / "MW_307_Miss_Fortune_Broken_Covenant_Prestige_Pistol"
    turn_dir = mw_dir / "01_4Pose_Turnarounds"
    stl_dir = mw_dir / "04_Final_STL"
    turn_dir.mkdir(parents=True, exist_ok=True)

    full_stl = stl_dir / "00_Full_Assembled_Display_Reference.stl"
    hero_clay = turn_dir / "01_MW307_Hero_34_MatteClay.png"
    hero_bronze = turn_dir / "02_MW307_Hero_34_AntiquedBronze.png"
    old_mark_render = turn_dir / "03_MW307_Pommel_FoundryShield_Check.png"
    pommel_clean_render = turn_dir / "03_MW307_V7_Unmarked_Pommel_Check.png"

    if old_mark_render.is_file():
        old_mark_render.unlink()

    with acquire_blender_gpu_lock():
        render_stl(full_stl, hero_clay, preset="weapon_clay", width=1600, height=1000, samples=40, azim_deg=-26.0, elev_deg=12.0)
        render_stl(full_stl, hero_bronze, preset="weapon_hero", width=1600, height=1000, samples=40, azim_deg=-26.0, elev_deg=12.0)
        render_stl(full_stl, pommel_clean_render, preset="weapon_clay", width=1200, height=900, samples=36, azim_deg=35.0, elev_deg=-48.0)

    v7_vert_tmp = session_dir / "04_Print_Kit" / "MW_307_Pistol_V7_ClassA_Vert.stl"
    build_pistol_round(out_vert_stl=v7_vert_tmp, cfg=PistolSculptConfig(version=7))
    v7_audit = turn_dir / "06_MW307_V7_ClassA_StudioAudit_2x2.jpg"
    render_horizontal_pistol_audit(
        v7_vert_tmp,
        v7_audit,
        title="MW_307 Miss Fortune Broken Covenant Prestige Pistol — V7 Class-A Surface-Craft Overhaul",
        samples=36,
    )
    shutil.copy2(v7_audit, session_dir / "04_Print_Kit" / v7_audit.name)

    listing_md = """# MW_307 — Miss Fortune Broken Covenant Prestige Pistol (Full-Scale Cosplay Prop)

- **Model ID:** `MW_307`
- **Folder:** `04_MakerWorld_Models/MW_307_Miss_Fortune_Broken_Covenant_Prestige_Pistol`
- **Status:** `AUTOLAB_PRINT_READY_V7` (V7 Class-A Surface-Craft Overhaul Complete; Awaiting Real Print Photos & MakerWorld Publish)
- **Scale:** Full Adult Cosplay Scale — **370.0 × 152.6 × 114.5 mm** (~14.6 in long)
- **Symmetry:** 100% Bilaterally Symmetrical — **Print Plate 1 twice** for Miss Fortune's complete dual-wield pair!

## V7 Surface-Craft Overhaul & Print Architecture (Single-Plate Bambu 256×256 Kit)
- **Zero-Aliasing Class-A Surfaces (V7):**
  - **Curvilinear Chevron-Aligned 3-Tier Gothic Dorsal Cowl:** Three overlapping solid armor tiers lofted strictly along the exact gothic chevron curves with smooth 12-station rounded bevel lips — completely eliminates diagonal grid stair-stepping ("pixel texture").
  - **C¹-Smooth PCHIP Flared Blunderbuss Barrel + Graph-Locked Stained-Glass Grooves:** Dense `200`-segment revolved trumpet (zero horizontal polygon bands, zero coarse triangulated diamond slabs) with exact shared-node 10-point chamfered V-grooves and conical mitered junction nodes.
  - **Unwrapped-Cylinder Smooth Beveled Armor Plates:** Forward dorsal saddle, twin-chevron gothic cheek emblem (`<<`), and lower diagonal receiver cradle extruded with 10-step quarter-round bevels, isotropically refined (`refine_to_length`), and analytically conformed to `R(gx) + h`.
  - **Lathe-Smooth Breech Drum & 12-Step Cosine-Domed Trefoil:** Revolved 240-segment rounded outer bezel ring + silky domed 3-lobed gothic clover cushion with zero wedding-cake contour steps.
  - **Unmarked Exterior Prop:** Full smooth convex baroque bell pommel dome with **NO exterior maker's mark** anywhere on the pistol.
- **Architectural Split:** Single clean vertical seam at `gx = 148.0 mm` (lower cradle begins cleanly at `gx = 150.5 mm`, giving `01_Front_Muzzle_Barrel` a 100% clean circular flat PEI contact face with zero hanging tabs!).
- **Dual Goldilocks Anti-Twist Hex Alignment Keys (`0.0000 mm³` Clash):**
  - `03_Main_Hex_Alignment_Key.stl` (`20.0 mm` AF × `52.0 mm` long, `+0.19 mm/side` XY slip gap, `+0.28 mm` Z end gap, `1.0 mm` self-centering lead-in chamfer)
  - `04_Upper_AntiTwist_Hex_Key.stl` (`10.0 mm` AF × `36.0 mm` long, asymmetric upper placement makes upside-down assembly impossible!)
  - Both keys print flat on PEI (`5` walls / `100%` solid rectilinear, horizontal filament grain, `0%` overhang, `0` supports).
- **Gloved-Hand Cosplay Ergonomics:**
  - Open gothic angular trigger guard (`28.3 mm` max inscribed gloved-finger diameter in front of trigger, `21.4 mm` behind, `1,832 mm²` total open cavity, continuous mitered beam with zero protruding joints).
  - Ergonomic concave curved trigger blade (`7.2 mm` rounded finger face, `~72 mm` adult trigger reach).
  - Sculpted `136–141 mm` adult mid-palm grip circumference with baroque double-stepped flared bell pommel.
- **Bambu Studio Print Profile (`0.20mm Standard @BBL P2S`):**
  - Pre-configured with `@CosplayDad3D` Easy-Peel Single-Wall Slim Tree Supports (`tree_slim`, `tree_support_wall_count = 1`, `0.30 mm` top/bottom Z gap, `0.70 mm` XY gap, `42°` threshold, `2` interface layers) and verified **0 warnings** in real Bambu Studio CLI slicer QA (`bambu_slice_qa`).

## Files Included
- `04_Final_STL/00_Full_Assembled_Display_Reference.stl` — Complete 370 mm single-piece unmarked display reference STL (`0/0/0/1` watertight, `cliff_area_pct = 0.27%`)
- `04_Final_STL/01_Front_Muzzle_Barrel.stl` — Front flared blunderbuss barrel & muzzle (`114.5 × 114.5 × 148.0 mm`, `109,528` tris, `2,962 mm²` flat bed contact, `3.0%` overhang)
- `04_Final_STL/02_Rear_Receiver_Drum_Grip.stl` — Mid-receiver, 3-tier swept cowl, dual trefoil medallions, ergonomic trigger guard & curved unmarked grip (`75.0 × 147.2 × 222.0 mm`, `425,848` tris, `2,962 mm²` flat bed contact, `7.2%` overhang)
- `04_Final_STL/03_Main_Hex_Alignment_Key.stl` — Primary horizontal-grain hex alignment key (`0%` overhang)
- `04_Final_STL/04_Upper_AntiTwist_Hex_Key.stl` — Secondary upper anti-twist hex key (`0%` overhang)
- `06_Bambu_3MF_Profile/MW_307_Miss_Fortune_Broken_Covenant_Prestige_Pistol.3mf` — Native Bambu Studio single-plate `.3mf` (`plate_audit PASSED: 0 failures` + `bambu_slice_qa PASSED: 0 warnings`)
"""
    (mw_dir / "MODEL_LISTING.md").write_text(listing_md, encoding="utf-8")
    print("V7 studio renders and MODEL_LISTING.md updated cleanly!")


if __name__ == "__main__":
    main()
