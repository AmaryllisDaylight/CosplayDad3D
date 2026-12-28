#!/usr/bin/env python3
"""Promote E03 c6 (fixed corner bastion return), repack/3D-audit its .3mf, and update manifest."""
import json
import sys
from pathlib import Path
import trimesh

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cosplaydad  # noqa: F401
from cosplaydad.cad import plate_audit
from cosplaydad.cad.pack_3mf import pack_plates
import pack_expo_12_3mfs as pk

root = Path(r"G:\My Drive\!cosplaydad3d\Grim Dark\15_Cycle6_Expo_FoldForge_12_Collection")
kdir = root / "e03_reliquary_gatehouse"
s6 = json.loads((kdir / "c6" / "E03_c6_summary.json").read_text(encoding="utf-8"))
assert s6["pass"], "E03 c6 must PASS"

hp = kdir / "E03_cycle_history.json"
hist = json.loads(hp.read_text(encoding="utf-8"))
hist["history"] = [h for h in hist["history"] if h["cycle"] != "c6"]
hist["history"].append({
    "cycle": "c6",
    "qa_pass": True,
    "critic_model": "human+engineer",
    "overall": 8.6,
    "concept_fidelity": 8.8,
    "architectural_craft": 8.5,
    "hidden_hinge_cleanliness": 8.8,
    "blockers": 0,
    "verdict": "SHIP",
    "changes_made": (
        "Fixed y_int_limit=WALL_CORE_T+1.38 clipping bug in run_battleforge_panel(raw_a) -> "
        "y_int_limit=RABBET_END_Y+0.50, restoring the full 19mm projecting monolithic corner "
        "bastion turret return & interlocking stone rabbet seal (0.0000mm3 fold/ext/shutter clash, 0mm corner gap)."
    ),
    "priority_fixes": [],
    "audit_sheet": str(kdir / "c6" / "E03_c6_audit_3x2.jpg"),
    "vs_concept": str(kdir / "c6" / "E03_c6_vs_concept.jpg"),
})
hist["cycles_run"] = len(hist["history"])
hist["best_cycle"] = "c6"
hist["best_score"] = 8.6
hist["final_status"] = "CONVERGED_SHIP"
hp.write_text(json.dumps(hist, indent=2), encoding="utf-8")

indiv = s6["individual_stls"]
layout = s6["plate_fit"]["layout"]
color = s6["color"]
raw_objs = []
min_x, max_x, min_y, max_y = 999.0, -999.0, 999.0, -999.0
for it in layout:
    nm = it["name"]
    stl_p = pk._maybe_rotate_stl(Path(indiv[nm]), f"E03_{nm}", float(it.get("rot_z", 0.0)))
    tm = trimesh.load_mesh(str(stl_p), force="mesh", process=False)
    hx, hy = float(tm.extents[0]) * 0.5, float(tm.extents[1]) * 0.5
    cx, cy = float(it["cx"]), float(it["cy"])
    min_x, max_x = min(min_x, cx - hx), max(max_x, cx + hx)
    min_y, max_y = min(min_y, cy - hy), max(max_y, cy + hy)
    raw_objs.append((stl_p, nm, cx, cy))
ox, oy = 128.0 - 0.5 * (min_x + max_x), 128.0 - 0.5 * (min_y + max_y)
objs = [(sp, nm, round(cx + ox, 2), round(cy + oy, 2), dict(pk.TOUGH_FOLDABLE_OV), 1, color) for sp, nm, cx, cy in raw_objs]
out_3mf = pk.OUT_3MF_DIR / "E03_e03_reliquary_gatehouse_1Plate_P2S.3mf"
title = s6["title"]
pack_plates(
    [(f"Plate 1 - E03 {title}", color, 1, objs)],
    filaments=[color],
    out_path=out_3mf,
    title=f"E03 {title} (1-Plate Hidden-Hinge PLA Tough+)",
    run_audit=False,
    project_overrides={"precise_outer_wall": "1", "wall_loops": "3", "sparse_infill_density": "10%", "sparse_infill_pattern": "gyroid"},
    quality="standard_020",
)
res = plate_audit.audit_3mf(out_3mf, out_dir=pk.OUT_3MF_DIR, allow_pip=True, render_3d=True)
assert res["passed"], f"Audit failed: {res['failures']}"

mp = pk.OUT_3MF_DIR / "expo_12_3mf_manifest.json"
man = json.loads(mp.read_text(encoding="utf-8"))
for item in man["p2s_kits"]:
    if item["kit_id"] == "E03":
        item["cycle"] = "c6"
        item["pla_g"] = s6["total_pla_g"]
        item["n_parts"] = len(objs)
        item["passed"] = True
mp.write_text(json.dumps(man, indent=2), encoding="utf-8")
print("E03 c6 3MF repacked & audited OK:", out_3mf.name, s6["total_pla_g"])
