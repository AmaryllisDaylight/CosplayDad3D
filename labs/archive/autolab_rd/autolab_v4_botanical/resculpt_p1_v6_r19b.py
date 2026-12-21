#!/usr/bin/env python3
"""Quick P1_StaffHead V6_R19 C-infinity Branch-Tangent Bark Re-Sculpt & Re-Render (~75s)."""
from __future__ import annotations
import json, sys, time
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

for _anc in Path(__file__).resolve().parents:
    if (_anc / "pyproject.toml").exists():
        if str(_anc) not in sys.path:
            sys.path.insert(0, str(_anc))
        break
LAB_DIR = Path(__file__).resolve().parent
if str(LAB_DIR) not in sys.path:
    sys.path.insert(0, str(LAB_DIR))

from botanical_render import render_botanical_batch
from build_props import BUILDERS
from build_props_v6_r19 import BUILDERS_V6_R19
from cosplaydad.cad.parts.arcane_botanical import batch_union
from cosplaydad.config import find_drive_root
from cosplaydad.labs.autolab import audit_prop_stl, compare_stl_to_concept
from judge_and_gallery import make_blind_ab
from run_v6_r19 import _stl_to_manifold, _write_clean_manifold
from v6_museum_sculpt import run_v6_sculpt_batch


def main() -> None:
    suite_dir = find_drive_root() / "06_Parametric_Suites" / "17_AutoLab_V4_Arcane_Botanical"
    concept_dir = suite_dir / "concepts"
    round_tag = "V6_R19"
    round_dir = suite_dir / "rounds" / round_tag
    aid = "P1_StaffHead"
    rspec = BUILDERS_V6_R19[aid]
    base_spec = BUILDERS[aid]
    t0 = time.time()

    primary_m, accent_m, crys_m, _diff_m, raw_strands = rspec["fn"]()
    combined_body_m = batch_union([primary_m, accent_m])
    full_m = batch_union([combined_body_m, crys_m])
    bb = full_m.bounding_box()
    cx, cy, dz = 0.5 * (bb[0] + bb[3]), 0.5 * (bb[1] + bb[4]), -bb[2]
    primary_m = primary_m.translate([-cx, -cy, dz])
    accent_m = accent_m.translate([-cx, -cy, dz])
    crys_m = crys_m.translate([-cx, -cy, dz])
    shifted_strands = [
        {"ctrl_pts": [[p[0] - cx, p[1] - cy, p[2] + dz] for p in st["ctrl_pts"]], "seed": st.get("seed", 1.0)}
        for st in raw_strands
    ]

    prefix = round_dir / f"{aid}_{round_tag}"
    prim_raw_stl = prefix.with_name(f"{prefix.name}_PrimaryRaw.stl")
    prim_stl = prefix.with_name(f"{prefix.name}_PrimaryLayer.stl")
    accent_stl = prefix.with_name(f"{prefix.name}_AccentLayer.stl")
    body_raw_stl = prefix.with_name(f"{prefix.name}_BodyRaw.stl")
    body_stl = prefix.with_name(f"{prefix.name}_Body.stl")
    crys_stl = prefix.with_name(f"{prefix.name}_Crystal.stl")
    core_stl = prefix.with_name(f"{prefix.name}_InnerCore.stl")
    veils_stl = prefix.with_name(f"{prefix.name}_InternalVeils.stl")
    full_stl = prefix.with_name(f"{prefix.name}_FullCV.stl")

    _write_clean_manifold(primary_m, prim_raw_stl, keep_largest=True)
    _write_clean_manifold(accent_m, accent_stl, keep_largest=False)
    run_v6_sculpt_batch([{
        "mode": "bogwood_zbrush_v6",
        "in_stl": str(prim_raw_stl),
        "out_stl": str(prim_stl),
        "z_protect_min": 72.0,
        "bark_amp_mm": 2.00,
        "voxel_size": 0.64,
        "target_tris": 180_000,
        "strands": shifted_strands,
    }])
    roots_sc = _stl_to_manifold(prim_stl)
    comb_sc = batch_union([roots_sc, accent_m])
    _write_clean_manifold(comb_sc, body_raw_stl, keep_largest=True, simplify_eps=0.0)
    full_sc = batch_union([comb_sc, crys_m])
    _write_clean_manifold(full_sc, full_stl, keep_largest=True)
    run_v6_sculpt_batch([{
        "mode": "watertight_metal_v6",
        "in_stl": str(body_raw_stl),
        "out_stl": str(body_stl),
        "keep_largest": True,
        "max_tris": 325_000,
    }])
    prim_raw_stl.unlink(missing_ok=True)
    body_raw_stl.unlink(missing_ok=True)

    qa_body = audit_prop_stl(body_stl, height_range_mm=(250.0, 420.0), max_width_mm=280.0, min_depth_mm=16.0)
    diff_img = prefix.with_name(f"{prefix.name}_CVDiff.png")
    concept_img = concept_dir / f"{aid}_Concept.jpg"
    cv = compare_stl_to_concept(stl_path=full_stl, concept_img_path=concept_img, out_diff_img=diff_img)
    print(
        f"P1_V6_R19b QA={qa_body['qa_pass']} tris={qa_body['triangles']} isl={qa_body['islands']} "
        f"open={qa_body['open_edges']} Sil={cv['silhouette_iou']:.1f}% Outer={cv['outer_envelope_iou']:.1f}% "
        f"Ch={cv['chamfer_dist_pct']:.2f}%",
        flush=True,
    )

    render_botanical_batch([{
        "body_stl": str(prim_stl), "collar_stl": str(accent_stl), "collar_material": rspec["collar_material"],
        "crystal_stl": str(crys_stl), "inner_core_stl": str(core_stl), "internal_veils_stl": str(veils_stl),
        "out_prefix": str(prefix), "hero_material": rspec["hero_material"], "crystal_material": rspec["crystal_material"],
        "hero_az": rspec["hero_az"], "led_mult": rspec["led_mult"], "macro_z_lo": base_spec["macro_z_lo"],
        "macro_z_hi": base_spec["macro_z_hi"], "macro_az": base_spec["macro_az"], "macro_el": base_spec["macro_el"],
        "split_angle_deg": rspec["split_angle_deg"], "render_standalone": True, "render_clay4": True,
        "concept_img": str(concept_img),
    }], samples=44)

    mp = round_dir / f"metrics_{round_tag}.json"
    md = json.loads(mp.read_text(encoding="utf-8"))
    md[aid]["qa_body"] = qa_body
    md[aid]["cv"] = cv
    mp.write_text(json.dumps(md, indent=2), encoding="utf-8")

    # Refresh InspectionBoard with updated P1!
    def fit(im, w, h, bg=(14, 17, 23)):
        im = im.convert("RGB")
        sc = min(w / im.width, h / im.height)
        nw, nh = max(1, int(im.width * sc)), max(1, int(im.height * sc))
        t = Image.new("RGB", (w, h), bg)
        t.paste(im.resize((nw, nh), Image.Resampling.LANCZOS), ((w - nw) // 2, (h - nh) // 2))
        return t

    sheet = Image.new("RGB", (2200, 1620), (12, 15, 21))
    d = ImageDraw.Draw(sheet)
    try:
        f = ImageFont.truetype("C:/Windows/Fonts/consolab.ttf", 18)
    except Exception:
        f = ImageFont.load_default()
    for i, a in enumerate(BUILDERS_V6_R19.keys()):
        y0 = 10 + i * 535
        d.text((14, y0), f"{a} — {round_tag}  (Concept | Audit3P: Hero/Clay/Macro | 4-View Clay | CV Mass Diff)", fill=(246, 222, 150), font=f)
        sheet.paste(fit(Image.open(concept_dir / f"{a}_Concept.jpg"), 360, 495), (12, y0 + 26))
        sheet.paste(fit(Image.open(round_dir / f"{a}_{round_tag}_Audit3P.png"), 980, 495), (382, y0 + 26))
        sheet.paste(fit(Image.open(round_dir / f"{a}_{round_tag}_Clay4View.png"), 420, 495), (1372, y0 + 26))
        sheet.paste(fit(Image.open(round_dir / f"{a}_{round_tag}_CVDiff.png"), 390, 495), (1802, y0 + 26))
    board_p = round_dir / f"{round_tag}_InspectionBoard.png"
    sheet.save(board_p, quality=92)
    ab = make_blind_ab(aid, "V6_R18", round_tag, seed=9195)
    print(f"P1_V6_R19b DONE in {time.time() - t0:.1f}s | AB:", ab["sheet"], ab["key"])


if __name__ == "__main__":
    main()
