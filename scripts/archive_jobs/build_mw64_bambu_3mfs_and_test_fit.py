#!/usr/bin/env python3
r"""
Builds & CLI-verifies all Native Bambu Studio (`02.08.02.61`) `.3mf` Print Profiles
and ~15-Minute Hinge-Cylinder + Snap-Cap Test-Fit `.3mf`s for `MW_64_Dragon_Shield_Door_Knocker`:

  1. Quick ~15-Minute Hinge-Only Test-Fit `.3mf`s (Cylinder Section + Snap Cap ONLY):
     • `Test_Fit_Hinge_Cylinder_And_Snap_Cap_Std_246mm.3mf`
     • `Test_Fit_Hinge_Cylinder_And_Snap_Cap_XL_12in.3mf`

  2. Production Bambu Studio `.3mf` Profiles:
     • `Dragon_Shield_Door_Knocker_Std_246mm_Plate1_Shield_P2S.3mf` (`256×256×256 mm` P2S)
     • `Dragon_Shield_Door_Knocker_Std_246mm_Plate2_Ring_SnapCap_And_Cleat_P2S.3mf` (`256×256×256 mm` P2S)
     • `Dragon_Shield_Door_Knocker_XL_12in_Complete_2Plates_H2S.3mf` (`340×320×340 mm` H2S, 2 plates)
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

import trimesh

SCRIPT_DIR = Path(__file__).resolve().parent
SCRIPTS_ROOT = SCRIPT_DIR.parent if SCRIPT_DIR.name == "archive_jobs" else SCRIPT_DIR
if str(SCRIPTS_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_ROOT))

from blender_auto_decimate import find_blender_exe
from manifold_seal_utils import audit_stl_watertight
from path_config import find_drive_root

BAMBU_BIN = Path(r"C:\Program Files\Bambu Studio\bambu-studio.exe")
BBL_PROFILES = Path(r"C:\Program Files\Bambu Studio\resources\profiles\BBL")
DRIVE_ROOT = find_drive_root()
MW64_DIR = DRIVE_ROOT / "04_MakerWorld_Models" / "MW_64_Dragon_Shield_Door_Knocker"
STL_DIR = MW64_DIR / "05_Final_STL_Under500k"
TEST_STL_DIR = MW64_DIR / "04_Blender_Working" / "Test_Fit_Hinge_Print"
OUT_3MF_DIR = MW64_DIR / "06_Bambu_3MF_Profile"


def ensure_hinge_cylinder_test_stls() -> tuple[Path, Path]:
    TEST_STL_DIR.mkdir(parents=True, exist_ok=True)
    out_std = TEST_STL_DIR / "Test_Hinge_Cylinder_Section_Std_246mm.stl"
    out_xl = TEST_STL_DIR / "Test_Hinge_Cylinder_Section_XL_12in.stl"
    if out_std.exists() and out_xl.exists():
        for p in (out_std, out_xl):
            wt = audit_stl_watertight(p)
            assert wt["is_closed_manifold"], f"Non-manifold test cylinder {p.name}: {wt}"
            m = trimesh.load(p, force="mesh")
            sp = m.bounds[1] - m.bounds[0]
            print(f"[TEST STL OK] {p.name}: {sp[0]:.2f} × {sp[1]:.2f} × {sp[2]:.2f} mm | {wt['triangles']:,} tris")
        return out_std, out_xl
    raise FileNotFoundError("Missing test cylinder STLs")


def build_native_bambu_3mf(
    items: list[tuple[Path, str, dict[str, str]]],
    plate_titles: list[str],
    out_3mf: Path,
    title: str,
    machine: str = "P2S",
    use_arrange: bool = True,
) -> None:
    if machine == "P2S":
        m_json = BBL_PROFILES / "machine" / "Bambu Lab P2S 0.4 nozzle.json"
        p_json = BBL_PROFILES / "process" / "0.16mm High Quality @BBL P2S.json"
        f_json = BBL_PROFILES / "filament" / "Bambu PLA Basic @BBL P2S.json"
    else:
        m_json = BBL_PROFILES / "machine" / "Bambu Lab H2S 0.4 nozzle.json"
        p_json = BBL_PROFILES / "process" / "0.16mm High Quality @BBL H2S.json"
        f_json = BBL_PROFILES / "filament" / "Bambu PLA Basic @BBL H2S.json"

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        staged_stls: list[Path] = []
        meta_by_key: dict[str, tuple[str, dict[str, str]]] = {}

        for seq, (stl_p, clean_lbl, ovr) in enumerate(items):
            assert stl_p.exists(), f"Missing STL: {stl_p}"
            kname = f"item_{seq:02d}_{stl_p.name}"
            cp = tmp / kname
            cp.write_bytes(stl_p.read_bytes())
            staged_stls.append(cp)
            meta_by_key[kname] = (clean_lbl, ovr)
            meta_by_key[cp.stem] = (clean_lbl, ovr)

        raw_3mf = tmp / "raw.3mf"
        cmd = [
            str(BAMBU_BIN),
            "--load-settings",
            f"{m_json};{p_json}",
            "--load-filaments",
            str(f_json),
        ]
        if use_arrange:
            cmd.extend(["--arrange", "1"])
        cmd.extend(["--export-3mf", str(raw_3mf), *[str(p) for p in staged_stls]])
        subprocess.run(cmd, check=True, capture_output=True, text=True, timeout=25)

        ET.register_namespace("", "http://schemas.microsoft.com/3dmanufacturing/core/2015/02")
        ET.register_namespace("BambuStudio", "http://schemas.bambulab.com/package/2021")
        ET.register_namespace("p", "http://schemas.microsoft.com/3dmanufacturing/production/2015/06")
        ns = {"m": "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"}

        with zipfile.ZipFile(raw_3mf, "r") as zin:
            cfg = json.loads(zin.read("Metadata/project_settings.config").decode("utf-8"))
            cfg["curr_bed_type"] = "Textured PEI Plate"
            cfg["layer_height"] = "0.16"
            cfg["initial_layer_print_height"] = "0.2"
            cfg["wall_loops"] = "4"
            cfg["wall_generator"] = "arachne"
            cfg["detect_thin_wall"] = "1"
            cfg["brim_type"] = "no_brim"
            cfg["enable_support"] = "1"
            cfg["support_type"] = "tree(auto)"
            cfg["support_on_build_plate_only"] = "1"
            cfg["support_top_z_distance"] = "0.2"
            cfg["enable_prime_tower"] = "0"
            cfg["sparse_infill_density"] = "15%"
            cfg["sparse_infill_pattern"] = "gyroid"
            cfg["filament_colour"] = ["#7A808A"]
            cfg["filament_type"] = ["PLA"]

            ms_root = ET.fromstring(zin.read("Metadata/model_settings.config").decode("utf-8"))
            for obj_el in ms_root.findall("object"):
                ovr: dict[str, str] = {}
                clean_lbl = ""
                for md in obj_el.findall("metadata"):
                    if md.attrib.get("key") == "name":
                        clean_lbl, ovr = meta_by_key[md.attrib["value"]]
                        md.set("value", clean_lbl)
                        break

                part_el = obj_el.find("part")
                ins_idx = list(obj_el).index(part_el) if part_el is not None else len(list(obj_el))
                for ok_k, ok_v in ovr.items():
                    obj_el.insert(ins_idx, ET.Element("metadata", {"key": ok_k, "value": ok_v}))
                    ins_idx += 1

                if part_el is not None and clean_lbl:
                    for pmd in part_el.findall("metadata"):
                        if pmd.attrib.get("key") in ("name", "source_file"):
                            pmd.set("value", f"{clean_lbl}.stl")

            plates = ms_root.findall("plate")
            if not use_arrange and len(items) == 1 and len(plates) == 1:
                pl0 = plates[0]
                if len(pl0.findall("model_instance")) == 0:
                    oid0 = ms_root.findall("object")[0].attrib["id"]
                    mi = ET.SubElement(pl0, "model_instance")
                    ET.SubElement(mi, "metadata", {"key": "object_id", "value": oid0})
                    ET.SubElement(mi, "metadata", {"key": "instance_id", "value": "0"})
                    ET.SubElement(mi, "metadata", {"key": "identify_id", "value": "99"})
            for idx_pl, pl_el in enumerate(plates):
                ptitle = plate_titles[idx_pl] if idx_pl < len(plate_titles) else f"Plate {idx_pl + 1}"
                for md in pl_el.findall("metadata"):
                    if md.attrib.get("key") == "plater_name":
                        md.set("value", ptitle)
                        break

            updated_ms_xml = ET.tostring(ms_root, encoding="utf-8", xml_declaration=True)

            root = ET.fromstring(zin.read("3D/3dmodel.model").decode("utf-8"))
            if not use_arrange and len(items) == 1:
                bw, bh = (128.0, 128.0) if machine == "P2S" else (170.0, 160.0)
                for b_it in root.findall("m:build/m:item", ns):
                    b_it.set("transform", f"1 0 0 0 1 0 0 0 1 {bw:.4f} {bh:.4f} 0")
                    b_it.set("printable", "1")
            for meta in root.findall("m:metadata", ns):
                if meta.attrib.get("name") == "Title":
                    meta.text = title
                elif meta.attrib.get("name") == "Designer":
                    meta.text = "@CosplayDad3D"
            updated_model_xml = ET.tostring(root, encoding="utf-8", xml_declaration=True)

            staged_3mf = tmp / "staged.3mf"
            with zipfile.ZipFile(staged_3mf, "w", compression=zipfile.ZIP_DEFLATED) as zout:
                zout.writestr("3D/3dmodel.model", updated_model_xml)
                zout.writestr("Metadata/model_settings.config", updated_ms_xml)
                zout.writestr("Metadata/project_settings.config", json.dumps(cfg, indent=4).encode("utf-8"))
                for info in zin.infolist():
                    if info.filename in (
                        "3D/3dmodel.model",
                        "Metadata/model_settings.config",
                        "Metadata/project_settings.config",
                    ):
                        continue
                    zout.writestr(info.filename, zin.read(info.filename))

        verified_3mf = tmp / "verified.3mf"
        res = subprocess.run(
            [str(BAMBU_BIN), "--export-3mf", str(verified_3mf), str(staged_3mf)],
            capture_output=True,
            text=True,
            timeout=25,
        )
        assert res.returncode == 0 and verified_3mf.exists(), f"Bambu CLI verify failed: {res.returncode} {res.stderr}"

        with zipfile.ZipFile(verified_3mf, "r") as zv:
            v_ms_txt = zv.read("Metadata/model_settings.config").decode("utf-8")
            v_ms = ET.fromstring(v_ms_txt)
            v_plates = v_ms.findall("plate")
            counts = [len(pl.findall("model_instance")) for pl in v_plates]
            assert sum(counts) == len(items), f"Object count mismatch: {counts} vs {len(items)}"
            if any(ov.get("enable_support") == "0" for _, _, ov in items):
                assert 'key="enable_support" value="0"' in v_ms_txt, "Per-object enable_support=0 lost!"
            print(f"[CLI VERIFIED] {out_3mf.name} ({machine}): {len(v_plates)} plate(s) {counts}")

        OUT_3MF_DIR.mkdir(parents=True, exist_ok=True)
        shutil.copy2(staged_3mf, out_3mf)
        print(f"[SAVED] {out_3mf.name} ({round(out_3mf.stat().st_size / 1024, 1)} KB)")


def main() -> None:
    test_cyl_std, test_cyl_xl = ensure_hinge_cylinder_test_stls()

    std_shield = STL_DIR / "Dragon_Shield_Door_Knocker_Std_246mm_1_SlideMount_Shield_mm.stl"
    std_ring = STL_DIR / "Dragon_Shield_Door_Knocker_Std_246mm_2_Swinging_Ring_mm.stl"
    std_cap = STL_DIR / "Dragon_Shield_Door_Knocker_Std_246mm_4_Hinge_Cylinder_Snap_Cap_mm.stl"

    xl_shield = STL_DIR / "Dragon_Shield_Door_Knocker_XL_12in_1_SlideMount_Shield_mm.stl"
    xl_ring = STL_DIR / "Dragon_Shield_Door_Knocker_XL_12in_2_Swinging_Ring_mm.stl"
    xl_cap = STL_DIR / "Dragon_Shield_Door_Knocker_XL_12in_4_Hinge_Cylinder_Snap_Cap_mm.stl"

    cleat = STL_DIR / "Dragon_Shield_Door_Knocker_3_Wall_Cleat_Bracket_MW60_mm.stl"

    no_sup_hw = {"enable_support": "0", "wall_loops": "4", "sparse_infill_density": "25%"}
    ring_ovr = {"enable_support": "1", "wall_loops": "4", "sparse_infill_density": "20%"}
    shield_ovr = {"enable_support": "1", "wall_loops": "3", "sparse_infill_density": "15%"}

    # 1) ~14-Minute Test-Fit `.3mf` — Standard 246 mm Hinge Cylinder Section + Snap Cap ONLY
    build_native_bambu_3mf(
        items=[
            (test_cyl_std, "Test_Hinge_Cylinder_Section_Std_246mm", ring_ovr),
            (std_cap, "4_Hinge_Cylinder_Snap_Cap_Std_246mm", no_sup_hw),
        ],
        plate_titles=["Test Fit (~14 min) - Std 246mm Hinge Cylinder + Snap Cap"],
        out_3mf=OUT_3MF_DIR / "Test_Fit_Hinge_Cylinder_And_Snap_Cap_Std_246mm.3mf",
        title="MW_64 Test Fit (~14 min) - Standard 246mm Hinge Cylinder & No-Glue Snap Cap",
        machine="P2S",
        use_arrange=True,
    )

    # 2) ~16-Minute Test-Fit `.3mf` — Grand XL 12" Hinge Cylinder Section + Snap Cap ONLY
    build_native_bambu_3mf(
        items=[
            (test_cyl_xl, "Test_Hinge_Cylinder_Section_XL_12in", ring_ovr),
            (xl_cap, "4_Hinge_Cylinder_Snap_Cap_XL_12in", no_sup_hw),
        ],
        plate_titles=["Test Fit (~16 min) - XL 12in Hinge Cylinder + Snap Cap"],
        out_3mf=OUT_3MF_DIR / "Test_Fit_Hinge_Cylinder_And_Snap_Cap_XL_12in.3mf",
        title="MW_64 Test Fit (~16 min) - Grand XL 12in Hinge Cylinder & No-Glue Snap Cap",
        machine="P2S",
        use_arrange=True,
    )

    # 3A) Standard 246 mm — Plate 1 (Dragon Shield, 256×256 P2S, pre-centered at 128,128 -> use_arrange=False!)
    build_native_bambu_3mf(
        items=[(std_shield, "Std_246mm_1_SlideMount_Shield", shield_ovr)],
        plate_titles=["Plate 1 - Std 246mm Dragon Shield"],
        out_3mf=OUT_3MF_DIR / "Dragon_Shield_Door_Knocker_Std_246mm_Plate1_Shield_P2S.3mf",
        title="MW_64 Dragon Shield Door Knocker - Standard 246mm Plate 1 (Shield)",
        machine="P2S",
        use_arrange=False,
    )

    # 3B) Standard 246 mm — Plate 2 (Swinging Ring + Snap Cap + Wall Cleat, 256×256 P2S)
    build_native_bambu_3mf(
        items=[
            (std_ring, "Std_246mm_2_Swinging_Ring", ring_ovr),
            (cleat, "3_Wall_Cleat_Bracket_MW60", no_sup_hw),
            (std_cap, "Std_246mm_4_Hinge_Cylinder_Snap_Cap", no_sup_hw),
        ],
        plate_titles=["Plate 2 - Std Ring + Snap Cap + Wall Cleat"],
        out_3mf=OUT_3MF_DIR / "Dragon_Shield_Door_Knocker_Std_246mm_Plate2_Ring_SnapCap_And_Cleat_P2S.3mf",
        title="MW_64 Dragon Shield Door Knocker - Standard 246mm Plate 2 (Ring + Snap Cap + Cleat)",
        machine="P2S",
        use_arrange=True,
    )

    # 4) Grand XL 12" — Complete 2-Plate H2S Kit (`340×320×340 mm`, native 2-plate `[1, 3]`!)
    build_native_bambu_3mf(
        items=[
            (xl_shield, "XL_12in_1_SlideMount_Shield", shield_ovr),
            (xl_ring, "XL_12in_2_Swinging_Ring", ring_ovr),
            (cleat, "3_Wall_Cleat_Bracket_MW60", no_sup_hw),
            (xl_cap, "XL_12in_4_Hinge_Cylinder_Snap_Cap", no_sup_hw),
        ],
        plate_titles=[
            "Plate 1 - Grand XL 12in Dragon Shield",
            "Plate 2 - XL Ring + Snap Cap + Wall Cleat",
        ],
        out_3mf=OUT_3MF_DIR / "Dragon_Shield_Door_Knocker_XL_12in_Complete_2Plates_H2S.3mf",
        title="MW_64 Celtic Dragon Shield Door Knocker - Grand XL 12in (304.8mm) Complete 2-Plate H2S Kit",
        machine="H2S",
        use_arrange=True,
    )


if __name__ == "__main__":
    main()
