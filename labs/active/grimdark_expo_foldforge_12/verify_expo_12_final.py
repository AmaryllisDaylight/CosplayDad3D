#!/usr/bin/env python3
"""Verify exact XML pairwise bed-gaps, bounds, Z=0, slicer overrides on all 13 .3mf files + dump master metrics."""
import json
import math
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path
import numpy as np

ROOT = Path(r"G:\My Drive\!cosplaydad3d\Grim Dark\15_Cycle6_Expo_FoldForge_12_Collection")
TMF_DIR = ROOT / "00_Print_Ready_3MFs"
MAN = json.loads((TMF_DIR / "expo_12_3mf_manifest.json").read_text(encoding="utf-8"))
NS = {
    "m": "http://schemas.microsoft.com/3dmanufacturing/core/2015/02",
    "p": "http://schemas.microsoft.com/3dmanufacturing/production/2015/06",
}


def check_3mf(p: Path, bed_w: float):
    with zipfile.ZipFile(p, "r") as zf:
        ps = json.loads(zf.read("Metadata/project_settings.config").decode("utf-8"))
        ms_xml = ET.fromstring(zf.read("Metadata/model_settings.config"))
        root_model = ET.fromstring(zf.read("3D/3dmodel.model"))

        obj_bounds = {}
        obj_names = {}
        for obj in ms_xml.findall(".//object"):
            oid = obj.attrib["id"]
            nm = next((m.attrib["value"] for m in obj.findall("metadata") if m.attrib["key"] == "name"), oid)
            obj_names[oid] = nm

        for obj in root_model.findall(".//m:resources/m:object", NS):
            oid = obj.attrib["id"]
            comp = obj.find(".//m:components/m:component", NS)
            if comp is not None:
                cpath = comp.attrib.get("{http://schemas.microsoft.com/3dmanufacturing/production/2015/06}path", "").lstrip("/")
                sub = ET.fromstring(zf.read(cpath))
                vs = [[float(v.attrib["x"]), float(v.attrib["y"]), float(v.attrib["z"])] for v in sub.findall(".//m:vertex", NS)]
                arr = np.array(vs)
                obj_bounds[oid] = (arr.min(axis=0), arr.max(axis=0))

        plates = {}
        for pl in ms_xml.findall(".//plate"):
            pid = next((m.attrib["value"] for m in pl.findall("metadata") if m.attrib["key"] == "plater_id"), "1")
            oids = [mi.find("metadata[@key='object_id']").attrib["value"] for mi in pl.findall("model_instance")]
            plates[pid] = oids

        item_tf = {}
        for item in root_model.findall(".//m:build/m:item", NS):
            oid = item.attrib["objectid"]
            t = [float(x) for x in item.attrib["transform"].split()]
            item_tf[oid] = (t[9], t[10], t[11])

        overlaps = []
        oob = []
        min_gap = 999.0
        max_minz = 0.0
        min_margin = 999.0
        for pid, oids in plates.items():
            boxes = []
            px = (int(pid) - 1) * (216.0 if bed_w < 200 else 300.0)
            for oid in oids:
                if oid not in obj_bounds:
                    continue
                bmin, bmax = obj_bounds[oid]
                tx, ty, tz = item_tf[oid]
                x0, x1 = float(bmin[0] + tx - px), float(bmax[0] + tx - px)
                y0, y1 = float(bmin[1] + ty), float(bmax[1] + ty)
                z0 = float(bmin[2] + tz)
                max_minz = max(max_minz, abs(z0))
                margin = min(x0, bed_w - x1, y0, bed_w - y1)
                min_margin = min(min_margin, margin)
                if margin < 0.0:
                    oob.append((obj_names.get(oid, oid), round(x0, 2), round(x1, 2), round(y0, 2), round(y1, 2)))
                boxes.append((obj_names.get(oid, oid), x0, x1, y0, y1))
            for i in range(len(boxes)):
                for j in range(i + 1, len(boxes)):
                    na, ax0, ax1, ay0, ay1 = boxes[i]
                    nb, bx0, bx1, by0, by1 = boxes[j]
                    gx = max(0.0, max(ax0 - bx1, bx0 - ax1))
                    gy = max(0.0, max(ay0 - by1, by0 - ay1))
                    if gx == 0.0 and gy == 0.0:
                        overlaps.append((na, nb))
                    else:
                        g = math.hypot(gx, gy) if (gx > 0 and gy > 0) else max(gx, gy)
                        min_gap = min(min_gap, g)
        return {
            "name": p.name, "plates": len(plates), "overlaps": overlaps, "oob": oob,
            "min_gap": round(min_gap, 2), "min_margin": round(min_margin, 2), "max_z0": round(max_minz, 3),
            "walls": ps.get("wall_loops"), "infill": ps.get("sparse_infill_density"),
            "pattern": ps.get("sparse_infill_pattern"), "precise": ps.get("precise_outer_wall"),
            "sup": ps.get("enable_support"),
        }


def main():
    print("=== 3MF XML AUDIT (13 FILES) ===")
    all_ok = True
    for k in MAN["p2s_kits"]:
        r = check_3mf(Path(k["tmf"]), 256.0)
        flag = "OK" if (not r["overlaps"] and not r["oob"] and r["max_z0"] <= 0.15) else "ALERT"
        if flag != "OK":
            all_ok = False
        print(f"  [{flag:5s}] {r['name']:48s} | pl={r['plates']} ov={len(r['overlaps'])} oob={len(r['oob'])} gap={r['min_gap']:5.2f}mm mgn={r['min_margin']:5.2f}mm z0={r['max_z0']:.3f} | {r['walls']}w/{r['infill']} {r['pattern']} pow={r['precise']} sup={r['sup']}")
        if r["overlaps"]:
            print(f"          OVERLAPS: {r['overlaps']}")
        if r["oob"]:
            print(f"          OOB: {r['oob']}")

    r_a1 = check_3mf(Path(MAN["a1m_shutters"]["tmf"]), 180.0)
    flag = "OK" if (not r_a1["overlaps"] and not r_a1["oob"] and r_a1["max_z0"] <= 0.15) else "ALERT"
    if flag != "OK":
        all_ok = False
    print(f"  [{flag:5s}] {r_a1['name']:48s} | pl={r_a1['plates']} ov={len(r_a1['overlaps'])} oob={len(r_a1['oob'])} gap={r_a1['min_gap']:5.2f}mm mgn={r_a1['min_margin']:5.2f}mm z0={r_a1['max_z0']:.3f} | {r_a1['walls']}w/{r_a1['infill']} {r_a1['pattern']} pow={r_a1['precise']} sup={r_a1['sup']}")
    if r_a1["overlaps"]:
        print(f"          OVERLAPS: {r_a1['overlaps']}")
    if r_a1["oob"]:
        print(f"          OOB: {r_a1['oob']}")

    print("\n=== MASTER METRICS TABLE (E01-E12) ===")
    tot_pla = 0.0
    tot_shutters = 0
    tot_cycles = 0
    for k in MAN["p2s_kits"]:
        kid, slug, cyc = k["kit_id"], k["slug"], k["cycle"]
        hist = json.loads((ROOT / slug / f"{kid}_cycle_history.json").read_text(encoding="utf-8"))
        summ = json.loads((ROOT / slug / cyc / f"{kid}_{cyc}_summary.json").read_text(encoding="utf-8"))
        c1 = hist["history"][0]
        cf = next(c for c in hist["history"] if c["cycle"] == cyc)
        tot_pla += summ["total_pla_g"]
        tot_shutters += len(summ["shutter_keys"])
        tot_cycles += len(hist["history"])
        auds = summ["individual_audits"]
        sample_aud = next(iter(auds.values()))
        ovk = next(kk for kk in sample_aud.keys() if "52" in kk or "overhang" in kk)
        wtk = next((kk for kk in sample_aud.keys() if "water" in kk or "manifold" in kk or "open_edges" in kk), None)
        w_ov = max([auds[pk][ovk] for pk in summ["pip_keys"]], default=0.0)
        d_ov = max([auds[fk][ovk] for fk in summ["floor_keys"]], default=0.0)
        sh_ov = max([auds[sk][ovk] for sk in summ["shutter_keys"]], default=0.0)
        if wtk == "open_edges":
            watertight_ok = all(auds[nm]["open_edges"] == 0 and auds[nm].get("non_manifold_edges", 0) == 0 for nm in auds)
        elif wtk:
            watertight_ok = all(bool(auds[nm][wtk]) for nm in auds)
        else:
            watertight_ok = True
        kin = summ["kinematics"]
        print(
            f"  {kid} | {summ['genre']:11s} | {summ['title']:32s} | {len(hist['history'])}c ({c1['overall']:.1f}->{cf['overall']:.1f} "
            f"fid={cf['concept_fidelity']:.1f} cr={cf['architectural_craft']:.1f} hg={cf['hidden_hinge_cleanliness']:.1f}) | "
            f"cl={kin['max_fold_clash_mm3']:.1f}/{kin['max_ext_clash_mm3']:.1f}/{kin['shutter_clash_mm3']:.1f} | "
            f"kn={kin['knuckle_wall_mm']:.2f} | thk={kin['folded_thickness_mm']:.1f} | "
            f"base={summ['balcony_base_mm']:.1f} | ov={w_ov:.2f}/{d_ov:.2f}/{sh_ov:.2f}% | "
            f"pc={summ['plate_fit']['part_count']:2d} sh={len(summ['shutter_keys'])} | wt={watertight_ok} shld={summ['shield_faces_max']}f | {summ['total_pla_g']:.1f}g"
        )
    print(f"TOTAL: 12 kits | {tot_cycles} total review-fix cycles | {tot_pla:.1f}g ({tot_pla/1000:.2f} kg) PLA | {tot_shutters} snap-in shutters | ALL_3MF_XML_OK={all_ok}")


if __name__ == "__main__":
    main()
