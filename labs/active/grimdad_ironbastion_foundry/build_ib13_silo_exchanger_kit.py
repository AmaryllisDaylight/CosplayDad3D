#!/usr/bin/env python3
"""
IB13 Heavy Armored Silo Tank & 9-Tube Heat Exchanger Yard — MacroForge Iterative CAD (`build_ib13_silo_exchanger_kit.py`)
===========================================================================================================================
Unanimous Concept `IB13A` Champion (8.9 Flash / 9.1 Pro, Image 4 DNA):
  - Modular 4-Piece Support-Free Heavy Industrial LOS Cover Yard (fits 1-plate P2S or 2-plate A1 Mini!):
    1. `IB13_Armored_Tank` (`118 x 54 x 58 mm`): 64-seg horizontal riveted steel boiler/fuel tank cradled in
       3 chamfered octagonal bolted saddle frames w/ full `<= 36 deg` belly skirts, dual side gauge/valve
       telemetry bays, heavy 6-spoke industrial cog bulkhead end-caps & `38 mm GrimDad` underside mark!
    2. `IB13_Heat_Exchanger_9Tube` (`118 x 54 x 58 mm`): Tight 3x3 (9-tube) domed pipe bundle in 3 matching
       octagonal bolted cradle frames w/ full equator inter-tube baffle webs, dual 9-port side manifold
       access cabinets w/ gauges & `38 mm GrimDad` underside mark!
    3. `IB13_Fuel_Drum_Cluster`: Compact ribbed 3-barrel steel drum cluster on beveled base (`0.00%` ov52!)
    4. `IB13_Supply_Crate`: Riveted X-braced armored industrial supply crate w/ bolted top lid!
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

import manifold3d as mf

sys.path.insert(0, str(Path(__file__).resolve().parent))
from foundry_lab_common import run_macro_cycle_export_and_render

from cosplaydad.cad.parts.foundry_factory_craft import (
    build_9tube_heat_exchanger_module,
    build_bolted_supply_crate,
    build_horizontal_armored_tank_module,
    build_industrial_drum_cluster,
)
from cosplaydad.cad.terrain_audit import TerrainAuditSpec


# Showcase scene layout: Tank at (-62, 0), Exchanger at (+62, 0), Drums at (-28, -56), Crate at (+28, -56)
IB13_MACRO_SHOTS: List[Dict[str, Any]] = [
    {
        "label": "S1. ARMORED TANK: COG BULKHEAD, TOP TURRET & OCTAGONAL SADDLE",
        "target": [-96.0, -4.0, 34.0],
        "az": -54.0, "el": 20.0, "dist": 152.0, "lens": 86.0, "rear_light": False,
    },
    {
        "label": "S2. ARMORED TANK: SIDE VALVE/GAUGE BAY, STAVES & DUAL RIVETS",
        "target": [-62.0, -24.0, 25.0],
        "az": -18.0, "el": 18.0, "dist": 148.0, "lens": 86.0, "rear_light": False,
    },
    {
        "label": "S3. 9-TUBE EXCHANGER: 3x3 SMOOTH FLANGED DOMES & CRADLE",
        "target": [98.0, -4.0, 30.0],
        "az": 54.0, "el": 20.0, "dist": 152.0, "lens": 86.0, "rear_light": False,
    },
    {
        "label": "S4. 9-TUBE EXCHANGER: 9-PORT HEX-UNION MANIFOLD & GAUGE",
        "target": [62.0, -24.0, 25.0],
        "az": 18.0, "el": 18.0, "dist": 148.0, "lens": 86.0, "rear_light": False,
    },
    {
        "label": "S5. 84-SEG 3-BARREL FUEL DRUMS ON SPILL-CONTAINMENT PALLET",
        "target": [-28.0, -56.0, 14.0],
        "az": -32.0, "el": 28.0, "dist": 116.0, "lens": 88.0, "rear_light": False,
    },
    {
        "label": "S6. RIVETED X-BRACED ARMORED SUPPLY CRATE, CLASPS & LID",
        "target": [28.0, -56.0, 12.0],
        "az": 32.0, "el": 26.0, "dist": 112.0, "lens": 88.0, "rear_light": False,
    },
]

IB13_CONTEXT_SHOTS: List[Dict[str, Any]] = [
    {"label": "C1. FULL HERO 3/4 FRONT INDUSTRIAL COVER YARD (4 PIECES)", "target": [0.0, -18.0, 26.0], "az": -32.0, "el": 28.0, "dist": 360.0, "lens": 54.0, "rear_light": False},
    {"label": "C2. FULL HERO 3/4 REAR TANK & 9-TUBE EXCHANGER DETAIL", "target": [0.0, -10.0, 26.0], "az": 148.0, "el": 26.0, "dist": 360.0, "lens": 54.0, "rear_light": True},
    {"label": "C3. FRONT OVERHANG HEATMAP (RED = >50 DEG)", "target": [0.0, -18.0, 26.0], "az": -24.0, "el": 10.0, "dist": 350.0, "lens": 54.0, "rear_light": False, "heatmap": True},
    {"label": "C4. REAR OVERHANG HEATMAP (RED = >50 DEG)", "target": [0.0, -10.0, 26.0], "az": 156.0, "el": 10.0, "dist": 350.0, "lens": 54.0, "rear_light": True, "heatmap": True},
]


def _build_ib13_kit(cycle_num: int = 1) -> Dict[str, Any]:
    tank = build_horizontal_armored_tank_module(length_x=118.0, width_y=54.0, height_z=58.0, mark_underside=True, seed=9501 + cycle_num)
    exch = build_9tube_heat_exchanger_module(length_x=118.0, width_y=54.0, height_z=58.0, mark_underside=True, seed=9601 + cycle_num)
    drums = build_industrial_drum_cluster(drum_r=8.4, drum_h=24.5)
    crate = build_bolted_supply_crate(length_x=34.0, width_y=22.0, height_z=21.0)
    return {
        "tank": tank,
        "exch": exch,
        "drums": drums,
        "crate": crate,
    }


def run_ib13_cycle(
    cycle_tag: str = "c1",
    *,
    cycle_num: int = 1,
    prev_blind_jpg: Optional[Path] = None,
    swap_ab: bool = False,
) -> Dict[str, Any]:
    built = _build_ib13_kit(cycle_num=cycle_num)
    assembled = [
        built["tank"].translate([-62.0, 0.0, 0.0]),
        built["exch"].translate([62.0, 0.0, 0.0]),
        built["drums"].translate([-28.0, -56.0, 0.0]),
        built["crate"].translate([28.0, -56.0, 0.0]),
    ]
    return run_macro_cycle_export_and_render(
        kit_id="IB13",
        folder_name="IB13_Silo_And_Exchanger_Yard",
        cycle_tag=cycle_tag,
        parts_bed={
            "Armored_Tank": built["tank"],
            "Heat_Exchanger_9Tube": built["exch"],
            "Fuel_Drum_Cluster": built["drums"],
            "Supply_Crate": built["crate"],
        },
        assembled_parts=assembled,
        part_specs={
            "Armored_Tank": TerrainAuditSpec(archetype="scatter_cover", bed="a1_mini", max_overhang_gt52_pct=3.0),
            "Heat_Exchanger_9Tube": TerrainAuditSpec(archetype="scatter_cover", bed="a1_mini", max_overhang_gt52_pct=3.0),
            "Fuel_Drum_Cluster": TerrainAuditSpec(archetype="scatter_cover", bed="a1_mini", max_overhang_gt52_pct=3.0),
            "Supply_Crate": TerrainAuditSpec(archetype="scatter_cover", bed="a1_mini", max_overhang_gt52_pct=3.0),
        },
        assembled_spec=TerrainAuditSpec(
            archetype="scatter_cover", bed="large", allow_multi_body=True, support_free_required=False,
        ),
        macro_shots=IB13_MACRO_SHOTS,
        context_shots=IB13_CONTEXT_SHOTS,
        clashes={},
        prev_blind_jpg=prev_blind_jpg,
        swap_ab=swap_ab,
    )


if __name__ == "__main__":
    tag = sys.argv[1] if len(sys.argv) > 1 else "c1"
    cnum = int(sys.argv[2]) if len(sys.argv) > 2 else int(tag.lstrip("c"))
    prev = Path(sys.argv[3]) if len(sys.argv) > 3 and sys.argv[3] else None
    swap = (len(sys.argv) > 4 and sys.argv[4].lower() == "swap")
    run_ib13_cycle(tag, cycle_num=cnum, prev_blind_jpg=prev, swap_ab=swap)
