"""Promote Champion R6 into canonical Google Drive folder MW_265_Stealth_Feline_Filigree_Coasters_And_Caddy."""

from __future__ import annotations

import json
import shutil
from pathlib import Path
from cosplaydad.config import find_drive_root


def main() -> None:
    drv = find_drive_root()
    lab = drv / "05_Concept_Vault_And_Lookbooks" / "AutoLab_Feline_Filigree_Coasters"
    champ = lab / "champion_r6"
    r6 = lab / "round_r6"

    mw265 = drv / "04_MakerWorld_Models" / "MW_265_Stealth_Feline_Filigree_Coasters_And_Caddy"
    d_concepts = mw265 / "02_Paint_And_Finish_Concepts"
    d_stls = mw265 / "05_Final_STL_Under500k"
    d_3mf = mw265 / "06_Bambu_3MF_Profile"
    d_photos = mw265 / "07_Real_Print_Photos"
    for d in (d_concepts, d_stls, d_3mf, d_photos):
        d.mkdir(parents=True, exist_ok=True)

    # 1. Final Watertight STLs
    shutil.copy2(champ / "Stealth_Feline_Filigree_Coaster_100mm.stl", d_stls / "01_Stealth_Feline_Filigree_Coaster_100mm.stl")
    shutil.copy2(champ / "Stealth_Feline_Filigree_Fluted_6Coaster_Caddy.stl", d_stls / "02_Stealth_Feline_Filigree_Fluted_6Coaster_Caddy.stl")

    # 2. Bambu Studio .3mf + Visual 3D Plate Audit
    shutil.copy2(champ / "Stealth_Feline_Filigree_Coaster_Set_Bambu_P2S.3mf", d_3mf / "MW_265_Stealth_Feline_Filigree_Coaster_Set_Bambu_P2S.3mf")
    shutil.copy2(champ / "Stealth_Feline_Filigree_Coaster_Set_Bambu_P2S_PlateAudit_3D.jpg", d_3mf / "MW_265_Stealth_Feline_Filigree_Coaster_Set_Bambu_P2S_PlateAudit_3D.jpg")
    shutil.copy2(champ / "plate_audit_report.json", d_3mf / "plate_audit_report.json")

    # 3. Concepts & AutoLab Anatomy / Evolution Proof
    shutil.copy2(lab / "concepts" / "concept_01_stealth_fluted_collar_set.jpg", d_concepts / "01_Concept_Stealth_Fluted_Collar_Set.jpg")
    shutil.copy2(lab / "concepts" / "concept_02_two_tone_gold_obsidian_lace_set.jpg", d_concepts / "02_Concept_Two_Tone_Gold_Obsidian_Lace_Set.jpg")
    shutil.copy2(champ / "Anatomy_4x_Concept1_vs_R6.jpg", d_concepts / "03_AutoLab_R6_Anatomy_4x_Proof.jpg")
    shutil.copy2(champ / "Evolution_Strip_R1_to_R6.jpg", d_concepts / "04_AutoLab_Evolution_R1_to_R6.jpg")

    # 4. Clearly Labeled 3D CAD Previews (until real physical test prints land in 07_Real_Print_Photos)
    shutil.copy2(r6 / "renders" / "10_full_set_studio_dark.png", d_photos / "3D_CAD_PREVIEW_01_Full_Set_Dark_Studio.png")
    shutil.copy2(r6 / "coaster_audit_2x2_r6.jpg", d_photos / "3D_CAD_PREVIEW_02_Coaster_Clay_2x2.jpg")
    shutil.copy2(r6 / "caddy_audit_2x2_r6.jpg", d_photos / "3D_CAD_PREVIEW_03_Caddy_Clay_2x2.jpg")

    # 5. QA Report
    shutil.copy2(r6 / "qa_report_r6.json", mw265 / "QA_REPORT.json")

    qa = json.loads((r6 / "qa_report_r6.json").read_text(encoding="utf-8"))
    c_vol = qa["qa_coaster_geo"]["volume_cm3"]
    d_vol = qa["qa_caddy_geo"]["volume_cm3"]

    listing = f"""# MW_265 — Stealth Feline Filigree Drink Coasters & Fluted Caddy (Cat Butt Prank!)

- **Model ID:** `MW_265`
- **Series:** Stealth Feline Filigree Collection (Sequel to `MW_19` Cat Butt Christmas Bauble) • Viral / Home Decor (`MW_200–299`)
- **Status:** `Prototyping / Test Print Ready` (AutoLab Champion `R6` promoted via unanimous Flash `8.6` & Pro `7.4` blind duel; 2-Plate `.3mf` 3D Plate Audit PASSED — `0` failures across `2` plates / `7` clickable objects; awaiting real print photos in `07_Real_Print_Photos/`)
- **Designer:** `@CosplayDad3D` (`COSPLAY / DAD 3D` Primary Armorer's Shield recessed flush on both Coaster `24 mm` and Caddy `26 mm` flat bases)
- **Primary Title Draft (`<= 50` chars):** `Stealth Cat Butt Filigree Coasters & Fluted Caddy` (`49/50`)
- **Category:** `Household > Decor`
- **Tags (10):** `coaster, coasters, cat, catbutt, prank, funny, gag gift, home decor, fluted, cat lover`
- **License & AIGC:** Standard Digital File License • `AIGC = NO` (100% pure-Python analytical 3D SDF parametric CAD — zero Tripo) • `Exclusive = ON` ready

---

## Measured Dimensions & Engineering QA (`Champion R6`)
- **Coaster (`01_Stealth_Feline_Filigree_Coaster_100mm.stl`):** `100.0 × 100.0 × 6.25 mm` • `267,162` tris • `0/0/0/1` watertight • `1.12%` surface cliffs • `0.12%` overhangs `>52°` • Solid volume `{c_vol:.1f} cm³`
  - Wide `56 mm` smooth satin center mug plateau framed by `26` shoulder-to-shoulder sculpted cat butts whose crowns sit co-planar at `Z = 5.72 mm` with the inner bead ring (zero mug wobble, zero glass suction, recessed `3.02 mm` drip channel catches condensation).
- **Fluted 6-Coaster Caddy (`02_Stealth_Feline_Filigree_Fluted_6Coaster_Caddy.stl`):** `114.9 × 114.9 × 51.6 mm` • `357,886` tris • `0/0/0/1` watertight • `0.64%` surface cliffs • **`0.0%` overhangs `>52°`** • Solid volume `{d_vol:.1f} cm³`
  - Holds up to **6 coasters** (`102.4 mm` ID = `1.20 mm` radial clearance, `0.000000 mm³` stack clash across all 6 coasters) • `72` crisp architectural vertical flutes • `30` intact standing cat butts stopping cleanly beside the `20.0 mm` framed front thumb slot (zero sliced cats).

---

## Print Profile (`06_Bambu_3MF_Profile/MW_265_Stealth_Feline_Filigree_Coaster_Set_Bambu_P2S.3mf`)
- **Printer / Profile:** `Bambu Lab P2S 0.4 nozzle` • `0.16mm Optimal @BBL P2S` (`0.16 mm` layers, `0.20 mm` first layer, `3` wall loops, `15%` gyroid infill, **Supports: OFF**, **Brim: OFF**)
- **Plate 1:** `4× Stealth Feline Filigree Coasters` (neat `2×2` grid on `256×256 mm` PEI — `4` separate clickable objects)
- **Plate 2:** `1× Fluted 6-Coaster Caddy + 2× Bonus Coasters` (`3` separate clickable objects — print Plate 1 + Caddy for a 4-coaster set, or both plates for the full 6-coaster set!)
- **Optional Zero-Poop Two-Tone Trick:** Add a single filament-change pause at `Z = 3.4 mm` on Plate 1 (e.g., Matte Charcoal base -> Silk Gold or Matte Bone top) to make all `26` cat butts pop with zero AMS purge waste.

---

## Bill of Materials (BOM) — Provisional Pre-Slice Estimate
| Item | Material / Finish | Estimated Qty / Mass | Notes |
| :--- | :--- | :--- | :--- |
| **Filament** | Bambu PLA Matte — Bone White / Limestone / Terracotta (or Charcoal) | ~`230–280 g` total (full 6-coaster + caddy set; finalize exact sliced grams in Bambu Studio) | Single-color support-free print; zero AMS required |
| **Hardware** | **NONE** | `0` | Zero screws, magnets, glue, or cork pads required |

---

## Story & Stealth Hook
From five feet away on your coffee table, this looks like a classy, boutique matte-stone fluted coaster set with a carved Victorian laurel frieze. Set down your mug, lean in close, and realize the entire collar—both the coaster border and the matching fluted caddy—is a proud procession of `MW_19`-style cat butts with raised curled tails!
"""
    (mw265 / "MODEL_LISTING.md").write_text(listing, encoding="utf-8")
    print(f"Created MW_265: {mw265}")
    for p in sorted(mw265.rglob("*")):
        if p.is_file():
            print(f"  {p.relative_to(mw265)}  ({p.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
