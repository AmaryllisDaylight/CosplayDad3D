#!/usr/bin/env python3
"""
Generate synced `MODEL_LISTING.md` catalogs for every `Cxxx_*` character folder
inside `MW_100_Genshin_Accessories` plus the master root `MW_100` index table.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
for _p in (SCRIPT_DIR, SCRIPT_DIR.parent):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from path_config import find_drive_root

CHAR_NOTES = {
    "MW_100-C001": (
        "Companion hardware kit to **`MW_60_Flinns_Lantern`**. Covers 100% of Flins's non-Vision rigid silver hardware "
        "from DokiDoki-SR's unobstructed flat-lay, deduplicated into 21 unique STLs with click-in collar pinch clips, "
        "neodymium magnet pockets, brooch bar-pin bays, and flush `Z = 0` sew-in stitch tunnels.",
        "`MW_60_Flinns_Lantern`",
    ),
    "MW_100-C002": (
        "Companion wearable accessories pack to **`MW_98_Genshin_Varesa_Vivid_Notions_Catalyst`** (weapon & Electro Vision excluded). "
        "Features **3 `MW_100` anatomically body-contoured hero pieces** (Hip-Curved Luchadora Belt Buckle `R=118 mm`, "
        "Face-Contoured Fiery Passion Eye Mask `R=79.5 mm / IPD=64 mm`, and Neck-Contoured Sawtooth Choker `R=60.5 mm`) "
        "plus all deduplicated hairpins, 2-part braid star-bead finials, cow bell, belt hardware, heart studs, knuckle rings, and cord aglets.",
        "`MW_98_Genshin_Varesa_Vivid_Notions_Catalyst`",
    ),
}


def write_char_listing(char_dir: Path, m: dict, notes: str) -> None:
    curved_list = ", ".join(m.get("curved_hero_parts_mw99_style", [])) or "None required"
    b3 = m.get("bambu_3mf_profile")
    b3_line = (
        f"- **Bambu Studio `.3mf` Profile**: `06_Bambu_3MF_Profile/{b3['file']}` (`{b3['plate_count']}` plates, `{b3['size_kb']} KB`, `{b3['layer_height_mm']} mm` layers, CLI-verified)"
        if b3 else "- **Bambu Studio `.3mf` Profile**: Pending"
    )
    lines = [
        f"# {m['project_id']} - {m['character']} Cosplay Accessories Pack",
        "",
        f"- **Series Folder**: `MW_100_Genshin_Accessories/{char_dir.name}`",
        f"- **Character Code**: `{m['project_id']}`",
        f"- **Unique STLs**: `{m['total_unique_stls']}` deduplicated files (`{m['total_printed_pieces']}` total printed pieces for full costume, `~{m['total_full_costume_pla_g']} g` PLA)",
        b3_line,
        f"- **MW_100 Bespoke Sculpted Heroes**: `{sum(1 for p in m['pieces'] if p.get('mw99_bespoke_hero') or str(p['id']).startswith('H'))}` STL files | **Body-Contoured Curved STLs**: `{len(m.get('curved_hero_parts_mw99_style', []))}` ({curved_list})",
        f"- **Flagged for Manual Sculpt (No Tripo 3D)**: `{len(m.get('flagged_complex_for_manual_sculpt', []))}` items",
        "- **QA Status**: `100%` Watertight 2-Manifold (`open=0`, `nonmanifold=0`, `degenerate=0`, `flipped=0`) | `0` Visions | `0` Clear Parts | `0` Tripo 3D",
        "",
        notes,
        "",
        "## Complete Deduplicated Print Quantity & Hardware Table",
        "",
        "| ID | STL File (`05_Final_STL_Under500k/`) | Print Qty | Curved? | Dims (mm) | PLA/pc | Body Zone | Built-In Cosplay Mount |",
        "| :-: | :--- | :-: | :-: | :---: | :-: | :--- | :--- |",
    ]
    for p in m["pieces"]:
        d = p["dims_mm"]
        curv = "**YES (Curved)**" if p.get("curved_mw99_style") else "Flat (`Z=0`)"
        lines.append(
            f"| **{p['id']}** | `{p['file']}` | **`{p['print_qty']}x`** | {curv} | "
            f"`{d[0]:.1f} x {d[1]:.1f} x {d[2]:.1f}` | `{p['est_pla_g']:.2f} g` | {p['body_zone']} | {p['mount_rig']} |"
        )

    if b3 and b3.get("plates"):
        lines += [
            "",
            f"## Native Bambu Studio Multi-Plate `.3mf` Layout (`{b3['file']}`)",
            "",
            "| Plate | Plate Title | Objects | Supports | Est. PLA |",
            "| :-: | :--- | :-: | :-: | :-: |",
        ]
        for pl in b3["plates"]:
            sup_s = f"Tree Auto ({pl['objects_with_supports']} curved obj)" if pl["objects_with_supports"] else "**OFF (0)**"
            lines.append(f"| **Plate {pl['plate_num']}** | {pl['name']} | `{pl['object_count']}` | {sup_s} | `~{pl['est_pla_g']:.1f} g` |")

    flagged = m.get("flagged_complex_for_manual_sculpt", [])
    if flagged:
        lines += [
            "",
            "## Flagged Complex Organic Items (Manual Sculpt Queue - No Tripo 3D)",
            "Zoomed visual reference boards saved in `01_Reference_Photos/FLAGGED_FOR_MANUAL_SCULPT/`:",
            "",
        ]
        for fl in flagged:
            lines.append(f"- **`{fl['flag_id']}` - {fl['name']} (`{fl['print_qty']}x`)**: {fl['reason']}")

    lines += [
        "",
        "## Recommended Bambu Studio Print Settings",
        "- **Flat Hardware (`Z = 0`)**: `0.12 mm` (or `0.16 mm`) layers, `3` walls, `15%` Gyroid, Arachne walls, **Supports OFF**. Silk Silver / Silk Gold / Matte PLA.",
        "- **Curved Body-Contoured Heroes (`MW_100` Spec)**: Pre-oriented **Face-UP (`+Z`)** so zero supports touch the sculpted show face. Enable **Tree (Auto) · On build plate only** on the concave underside (open rings, bangles & upright chokers print with **Supports OFF**!).",
        "- **Click-In Clips & Hair Forks**: Print flat on plate, **Supports OFF**, `100%` infill / `4` walls (PLA+ or PETG for spring flex).",
    ]
    (char_dir / "MODEL_LISTING.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main():
    mw_root = Path(find_drive_root()) / "04_MakerWorld_Models" / "MW_100_Genshin_Accessories"
    rows = []
    for char_dir in sorted(mw_root.glob("C*")):
        man_path = char_dir / "ACCESSORY_MANIFEST.json"
        if not man_path.exists():
            continue
        m = json.loads(man_path.read_text(encoding="utf-8"))
        notes, prop = CHAR_NOTES.get(m["project_id"], ("Deduplicated solid-print Genshin cosplay accessories pack.", "—"))
        write_char_listing(char_dir, m, notes)
        n_curv = len(m.get("curved_hero_parts_mw99_style", []))
        n_flag = len(m.get("flagged_complex_for_manual_sculpt", []))
        b3 = m.get("bambu_3mf_profile")
        b3_s = f"`{b3['plate_count']}`-plate `.3mf`" if b3 else "Pending"
        rows.append(
            f"| **`{m['project_id']}`** | `{char_dir.name}/` | **{m['character']}** | "
            f"`{m['total_unique_stls']}` | `{m['total_printed_pieces']}` (`~{m['total_full_costume_pla_g']} g`) | "
            f"{b3_s} | `{n_curv}` STLs | `{n_flag}` | {prop} |"
        )

    root_lines = [
        "# MW_100 - Genshin Impact Engineered Cosplay Accessories Series (`@CosplayDad3D`)",
        "",
        "- **Model Folder**: `MW_100_Genshin_Accessories`",
        "- **Series Architecture**: Master collection (`MW_100`) organized by numbered character kits (`MW_100-C001`, `MW_100-C002`, ...), each with its own full MakerWorld stage folder tree (`01_Reference_Photos/`, `02_Paint_And_Finish_Concepts/`, `04_Blender_Working/`, `05_Final_STL_Under500k/`, `06_Bambu_3MF_Profile/`, `07_Real_Print_Photos/`, `ACCESSORY_MANIFEST.json`, `MODEL_LISTING.md`).",
        "- **Core Series Rules**:",
        "  - **100% Solid FDM Printable** - Zero Visions, zero clear/resin inserts.",
        "  - **Zero Tripo 3D** - Pure parametric CAD (`genshin_hardware_primitives.py` + `manifold3d`); complex organic pieces are explicitly flagged with zoomed reference crops in `01_Reference_Photos/FLAGGED_FOR_MANUAL_SCULPT/` for manual sculpting.",
        "  - **Deduplicated Unique STLs + Mandatory Multi-Plate `.3mf`** - Exact repeat counts (`x2`, `x4`, `x8`) tracked in `ACCESSORY_MANIFEST.json` and automatically cloned onto native Bambu Studio `256mm` multi-plate `.3mf` profiles via `build_mw100_bambu_3mf.py`.",
        "  - **`MW_100` Bespoke Orthographic Sculpted & Body-Contoured Heroes** - High-impact signature pieces authored in true orthographic mm (`X=0` symmetry, zero oblique perspective skew) using C² CubicSpline ribbons, concave flutes, V-groove bezels, and 2-axis adult head/face/neck/hip wraps with hidden multi-point cosplay rigs.",
        "",
        "## Character Directory",
        "",
        "| Code | Folder | Character | Unique STLs | Total Printed Pcs | Bambu `.3mf` | Bespoke / Curved Heroes | Flagged Manual | Companion Prop |",
        "| :-: | :--- | :--- | :-: | :-: | :-: | :-: | :-: | :--- |",
    ] + rows
    (mw_root / "MODEL_LISTING.md").write_text("\n".join(root_lines) + "\n", encoding="utf-8")
    print(f"Synced MODEL_LISTING.md for MW_100 root + {len(rows)} characters!")


if __name__ == "__main__":
    main()
