#!/usr/bin/env python3
"""Stage MW_313_Genshin_Arlecchino_Chest_Brooch final STL, Evolution Strip, Scorecard, and metadata."""

from __future__ import annotations

import json
import shutil
from datetime import datetime
from cosplaydad.config import find_drive_root
from cosplaydad.labs.autolab import AutoLabSession

mw_dir = find_drive_root() / "04_MakerWorld_Models" / "MW_313_Genshin_Arlecchino_Chest_Brooch"
mw_auto = mw_dir / "AutoLab"
stl_dir = mw_dir / "05_Final_STL_Under500k"
stl_dir.mkdir(parents=True, exist_ok=True)
(mw_dir / "06_Bambu_3MF_Profile").mkdir(parents=True, exist_ok=True)

src_bed = mw_auto / "01_Rounds" / "R1_c2_base" / "MW_313_Arlecchino_Chest_Brooch_R1_c2_base_bed.stl"
dst_stl = stl_dir / "MW_313_Arlecchino_Chest_Brooch_C2_Symmetric_PrintReady.stl"
shutil.copy2(src_bed, dst_stl)
shutil.copy2(src_bed, mw_auto / "03_Champion" / "MW_313_Arlecchino_Chest_Brooch_CHAMPION_bed.stl")

sess = AutoLabSession(
    mw_auto,
    "MW_313_Arlecchino_Chest_Brooch",
    mw_auto / "01_concept_C2_symmetric_0deg.png",
    domain="organic",
    target_height_mm=121.0,
)

stages = [
    {
        "label": "R1 C2 CHAMPION\n(Pro 7.6 | W-MAE 0.007 | 0.39% cliff)",
        "img": str(mw_auto / "01_Rounds" / "R1_c2_base" / "MW_313_Arlecchino_Chest_Brooch_R1_c2_base_00_ortho_clay.png"),
        "decision": "KEEP",
    },
    {
        "label": "R2 FEATHERED BARB\n(REVERTED: Pro TIE)",
        "img": str(mw_auto / "01_Rounds" / "R2_c2_collector" / "MW_313_Arlecchino_Chest_Brooch_R2_c2_collector_00_ortho_clay.png"),
        "decision": "REVERT",
    },
    {
        "label": "R3 HEAVY BARB\n(REVERTED: Split)",
        "img": str(mw_auto / "01_Rounds" / "R3_c2_star_calyx" / "MW_313_Arlecchino_Chest_Brooch_R3_c2_star_calyx_00_ortho_clay.png"),
        "decision": "REVERT",
    },
    {
        "label": "R4 SMOOTH CALYX\n(REVERTED: Pro held R1 7.6)",
        "img": str(mw_auto / "01_Rounds" / "R4_c2_smooth_master" / "MW_313_Arlecchino_Chest_Brooch_R4_c2_smooth_master_00_ortho_clay.png"),
        "decision": "REVERT",
    },
]
evo_p = sess.compose_evolution(stages, out_path=mw_auto / "MW_313_Evolution.jpg")
grade_res = sess.grade(out_png=mw_auto / "MW_313_Process_Scorecard.png")

summary = {
    "mw_id": "MW_313",
    "title": "Genshin Impact Arlecchino Chest Center Brooch (C2 Symmetric)",
    "status": "Ready for Test Print",
    "champion_round": "R1_c2_base",
    "symmetry": "Exact C2 (180-degree rotational) verified against official portrait, Cults3D silvveri render & MakerWorld IMlambo print",
    "dims_mm": [112.67, 120.36, 17.6],
    "triangles": 58296,
    "watertight": True,
    "islands": 1,
    "cliff_area_pct": 0.39,
    "overhang_gt55_pct": 0.56,
    "silhouette_iou_pct": 93.29,
    "width_profile_mae": 0.007,
    "blind_pro_score": 7.6,
    "rear_mounts": [
        "32.5 mm rounded-capsule horizontal brooch bar-pin bay (45-deg roof)",
        "4 C2-symmetric recessed zero-support sew-in stitch tunnels",
    ],
    "print_profile": "0.12mm High Quality, 0 supports, 0 brim",
    "references": {
        "makerworld": "https://makerworld.com/en/models/3101218-arlecchino-the-knave-chest-floral-accessory-genshi#profileId-3495602",
        "cults3d_silvveri": "https://cults3d.com/en/3d-model/fashion/arlecchino-brooch-for-cosplay-genshin-impact-instant-download-stl-file-for-3",
        "cults3d_tavi": "https://cults3d.com/en/3d-model/fashion/genshin-impact-arlecchino-brooch-stl-files-for-3d-print",
    },
    "updated_at": datetime.now().isoformat(timespec="seconds"),
}
(mw_dir / "build_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

listing_md = """# MW_313 - Arlecchino Chest Center Brooch (Genshin Impact Cosplay)

- **Status:** Ready for Test Print (AutoLab Converged - awaiting real test-print photos before MakerWorld upload)
- **Category:** Props & Cosplays > Costumes
- **Symmetry:** Exact `C2` (`180 deg` rotational) symmetry verified against official Genshin Impact references, Cults3D (`silvveri`), and MakerWorld (`IMlambo`): Upper-Left & Lower-Right steep gothic flame plumes + Upper-Right & Lower-Left wide flame plumes + 4 soaring faceted cardinal diamond spearheads + 4-pointed faceted crimson center diamond.
- **Dimensions:** `112.7 x 120.4 x 17.6 mm` (Teen / Adult cosplay scale, ~4.75 in tall)
- **Print Settings:** `0.12 mm High Quality`, `3` walls, `15%` Gyroid infill, **ZERO supports**, **ZERO brim** (dead-flat `Z = 0.0 mm` PEI backplate)
- **Hidden Rear Cosplay Hardware:**
  - Flush rounded-capsule **32.5 mm horizontal brooch bar-pin bay** (`45 deg` self-supporting roof, zero front breakthrough)
  - **4 recessed zero-support sew-in stitch tunnels** (sew straight onto a shirt/collar like a shank button, or glue a 32 mm metal bar pin)
- **Paint-Ready Craftsmanship:** Single monolithic solid piece (`islands = 1`, `0/0/0/1` closed watertight manifold) with crisp `0.65 mm` recessed jeweler paint-border seams around the central 4-point star gem and all 4 marquise ruby cabochons.

## Bill of Materials (BOM)
| Item | Material / Spec | Quantity | Notes |
| :--- | :--- | :--- | :--- |
| Brooch Body | Matte Black or Charcoal PLA | ~32-42 g | Printed flat face-up at 0.12 mm layer height, 0 supports |
| Hardware (Optional) | 32 mm Metal Brooch Bar Pin Back | 1 pc | Fits flush into rear capsule bay (Hardware: NONE required if using rear sew-in stitch tunnels) |
"""
(mw_dir / "MODEL_LISTING.md").write_text(listing_md, encoding="utf-8")

print("STAGED STL:", dst_stl)
print("EVOLUTION:", evo_p)
print("PROCESS GRADE:", grade_res.get("process_grade_out_of_10"))
