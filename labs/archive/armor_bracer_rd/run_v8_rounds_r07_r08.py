#!/usr/bin/env python3
"""Runner for V8 Silhouette & Structural Subunit Lab — Batch 3 (R07 High-Craft + R08 Overdrive Ceiling Test)."""

from pathlib import Path
import subprocess
import sys

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import v8_silhouette_subunits_forge as v8


def main() -> None:
    rounds = {
        "R07": {
            "W1": v8.V8SubunitConfig(
                round_code="R07",
                hypothesis="AI Ckpt2 Fix: 100% blind inner-bore footman strap tunnels (0.00mm exterior poke!), sharp saber parry-fin apex, linear wedge-tapered C0 ribs, punchy 0.88x axial proportion.",
                enable_spine_and_facets=True,
                enable_rim_molding=True,
                enable_ribs_and_fullers=True,
                enable_bosses_and_rivets=True,
                enable_secondary_steps=True,
                recessed_inner_bore_straps=True,
                sharp_saber_tips=True,
                axial_scale=0.88,
                cuff_wrap_expand_mm=13.0,
                asymmetry_gain=1.14,
                wing_flare_mm=20.5,
                wrist_pike_scale=1.20,
                crown_extension_scale=1.08,
                spine_height_mm=5.6,
                fuller_depth_mm=2.45,
                rim_width_mm=4.1,
                rim_height_mm=2.15,
                grid_res_mm=0.31,
                tip_blunt_sigma=0.45,
            ),
            "W2": v8.V8SubunitConfig(
                round_code="R07",
                hypothesis="AI Ckpt2 Fix: 100% blind inner-bore strap tunnels, flat-chamfered 45-deg gothic ogee moldings, bold 5.6mm dome rivets, razor-faceted wrist diamond crest, punchy 0.89x axial proportion.",
                enable_spine_and_facets=True,
                enable_rim_molding=True,
                enable_ribs_and_fullers=True,
                enable_bosses_and_rivets=True,
                enable_secondary_steps=True,
                recessed_inner_bore_straps=True,
                sharp_saber_tips=True,
                axial_scale=0.89,
                cuff_wrap_expand_mm=6.0,
                asymmetry_gain=1.18,
                wing_flare_mm=19.0,
                wrist_pike_scale=1.15,
                crown_extension_scale=1.07,
                spine_height_mm=5.8,
                fuller_depth_mm=2.05,
                rim_width_mm=4.0,
                rim_height_mm=2.20,
                lame_step_mm=4.9,
                cusp_fang_mm=12.4,
                grid_res_mm=0.31,
                tip_blunt_sigma=0.44,
            ),
            "W3": v8.V8SubunitConfig(
                round_code="R07",
                hypothesis="AI Ckpt2 Fix: 100% blind inner-bore strap tunnels, crescent-hook scythe outer horns around deep circular moon-cutouts, stepped recessed bat-wing web dishes (kill diagonal tubes!), compact <=248mm axial span.",
                enable_spine_and_facets=True,
                enable_rim_molding=True,
                enable_ribs_and_fullers=True,
                enable_bosses_and_rivets=True,
                enable_secondary_steps=True,
                recessed_inner_bore_straps=True,
                sharp_saber_tips=True,
                batwing_recessed_dishes=True,
                axial_scale=0.84,
                cuff_wrap_expand_mm=5.5,
                wing_flare_mm=18.5,
                waist_pinch_mm=1.32,
                wrist_pike_scale=1.16,
                crown_extension_scale=1.07,
                horn_scythe_incurve_mm=20.5,
                spine_height_mm=5.8,
                fuller_depth_mm=2.65,
                rim_width_mm=4.1,
                rim_height_mm=2.20,
                cusp_fang_mm=11.6,
                grid_res_mm=0.31,
                tip_blunt_sigma=0.44,
            ),
        },
        "R08": {
            "W1": v8.V8SubunitConfig(
                round_code="R08",
                hypothesis="OVERDRIVE CEILING TEST (+30% drama): Soaring +24.5mm flared saber parry-fin, 2-tier overlapping wing-collar lamina, 66% deep radial cutaway, -2.85mm deep concave fullers.",
                enable_spine_and_facets=True,
                enable_rim_molding=True,
                enable_ribs_and_fullers=True,
                enable_bosses_and_rivets=True,
                enable_secondary_steps=True,
                recessed_inner_bore_straps=True,
                sharp_saber_tips=True,
                wing_collar_lamina=True,
                axial_scale=0.88,
                cuff_wrap_expand_mm=14.5,
                asymmetry_gain=1.24,
                wing_flare_mm=24.5,
                waist_pinch_mm=1.35,
                wrist_pike_scale=1.30,
                crown_extension_scale=1.18,
                spine_height_mm=6.9,
                fuller_depth_mm=2.85,
                rim_width_mm=4.3,
                rim_height_mm=2.45,
                grid_res_mm=0.31,
                tip_blunt_sigma=0.42,
            ),
            "W2": v8.V8SubunitConfig(
                round_code="R08",
                hypothesis="OVERDRIVE CEILING TEST (+30% drama): 6.2mm massive sawtooth lame risers, +28% wider asymmetric ulnar fangs (15.2mm), +7.4mm razor spine keel, +23mm winged elbow bell flare.",
                enable_spine_and_facets=True,
                enable_rim_molding=True,
                enable_ribs_and_fullers=True,
                enable_bosses_and_rivets=True,
                enable_secondary_steps=True,
                recessed_inner_bore_straps=True,
                sharp_saber_tips=True,
                axial_scale=0.89,
                cuff_wrap_expand_mm=6.5,
                asymmetry_gain=1.32,
                wing_flare_mm=23.5,
                waist_pinch_mm=1.30,
                wrist_pike_scale=1.26,
                crown_extension_scale=1.14,
                spine_height_mm=7.4,
                fuller_depth_mm=2.55,
                rim_width_mm=4.2,
                rim_height_mm=2.45,
                lame_step_mm=6.2,
                cusp_fang_mm=15.2,
                grid_res_mm=0.31,
                tip_blunt_sigma=0.42,
            ),
            "W3": v8.V8SubunitConfig(
                round_code="R08",
                hypothesis="OVERDRIVE CEILING TEST (+30% drama): Extreme wasp-waisted bat-wing cinch (1.62x), +23.5mm flared scythe-hook trident (25mm incurve), +7.5mm towering gothic keel & -3.35mm deep fullers.",
                enable_spine_and_facets=True,
                enable_rim_molding=True,
                enable_ribs_and_fullers=True,
                enable_bosses_and_rivets=True,
                enable_secondary_steps=True,
                recessed_inner_bore_straps=True,
                sharp_saber_tips=True,
                batwing_recessed_dishes=True,
                axial_scale=0.84,
                cuff_wrap_expand_mm=6.0,
                wing_flare_mm=23.5,
                waist_pinch_mm=1.62,
                wrist_pike_scale=1.28,
                crown_extension_scale=1.15,
                horn_scythe_incurve_mm=25.0,
                spine_height_mm=7.3,
                fuller_depth_mm=3.35,
                rim_width_mm=4.3,
                rim_height_mm=2.45,
                cusp_fang_mm=14.2,
                grid_res_mm=0.31,
                tip_blunt_sigma=0.42,
            ),
        },
    }

    recs = v8.run_round_configs(rounds)
    bad = [r for r in recs if not r["ok"]]
    if bad:
        raise RuntimeError(f"QA failures in R07..R08: {bad}")

    lab_dir = v8.get_v8_lab_dir()
    subprocess.run(
        [
            sys.executable,
            str(SCRIPT_DIR / "render_v8_silhouette_10round_lab.py"),
            "--lab-dir",
            str(lab_dir),
            "--rounds",
            "R07",
            "R08",
        ],
        check=True,
    )


if __name__ == "__main__":
    main()
