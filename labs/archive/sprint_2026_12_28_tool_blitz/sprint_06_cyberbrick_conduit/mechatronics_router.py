#!/usr/bin/env python3
"""
CyberBrick (`CB_##`) & EmberCore (`ESP32`/LED) Mechatronics CAD Co-Design Engine
================================================================================
Unified top-level orchestrator (`mechatronics_router.py`) combining:
  1. `hardware_envelopes.py` — Parametric keep-out, service-insertion, and plug-
     clearance `manifold3d` envelopes verified against official Bambu Drive STLs.
  2. `conduit_router.py`     — C1-smooth 3D wire-conduit router (`>= 6.0 mm` bend
     radius, zero-support `+Z` teardrop roof) + ground-truth Virtual-Ball Passability
     & Remaining Wall Thickness verifier on actual exported STLs.
  3. `cyberbrick_docgen.py`  — Official-parser-validated CyberBrick `.json` configs,
     MicroPython `boot.py` `.zip` bundler (`<= 800 kB` / `<= 250 kB`), BOM optimizer,
     and `1920x1080` visual Control Layout & Wiring Diagram PNG renderer.
  4. Canonical `@CosplayDad3D` SDK integration:
     - `cosplaydad.cad.stl_io.export_watertight_stl` (`0/0/1` closed 2-manifold)
     - `cosplaydad.cad.parts.print_assembly.apply_foundry_mark_to_flat_face`
       (full `COSPLAY / DAD 3D` Armorer's Shield `>= 20 mm`, NEVER retired `CD3D`)
     - `cosplaydad.cad.pack_3mf` (`0.20mm Standard @BBL P2S`, separate `<object>` per part)
     - `cosplaydad.cad.plate_audit` & `cosplaydad.cad.bambu_slice_qa` (real Bambu CLI QA!)
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import manifold3d as mf
import numpy as np
import trimesh

from cosplaydad.cad import bambu_slice_qa, pack_3mf, plate_audit
from cosplaydad.cad.mesh_qa import audit_stl_watertight
from cosplaydad.cad.parts.print_assembly import apply_foundry_mark_to_flat_face
from cosplaydad.cad.stl_io import export_watertight_stl

try:
    from .conduit_router import (
        ConduitSpaceField,
        ConduitSpec,
        PortEndpoint,
        RoutedConduit,
        VirtualBallAudit,
        route_conduit,
        verify_virtual_ball_passability,
    )
    from .cyberbrick_docgen import (
        ControlMapping,
        ManifestModule,
        MechatronicsProjectDoc,
        WireRouteDoc,
        build_cyberbrick_json_config,
        compute_makers_supply_bom,
        generate_micropython_bundle,
        render_wiring_and_control_diagram,
        validate_cyberbrick_json_official,
    )
    from .hardware_envelopes import (
        EMBERCORE_DIFFUSER_WALL_MM,
        PlacedModule,
        build_concentric_diffuser_sleeve,
        get_hardware_spec,
    )
except ImportError:
    from conduit_router import (
        ConduitSpaceField,
        ConduitSpec,
        PortEndpoint,
        RoutedConduit,
        VirtualBallAudit,
        route_conduit,
        verify_virtual_ball_passability,
    )
    from cyberbrick_docgen import (
        ControlMapping,
        ManifestModule,
        MechatronicsProjectDoc,
        WireRouteDoc,
        build_cyberbrick_json_config,
        compute_makers_supply_bom,
        generate_micropython_bundle,
        render_wiring_and_control_diagram,
        validate_cyberbrick_json_official,
    )
    from hardware_envelopes import (
        EMBERCORE_DIFFUSER_WALL_MM,
        PlacedModule,
        build_concentric_diffuser_sleeve,
        get_hardware_spec,
    )


@dataclass
class WireRequest:
    name: str
    from_module: str
    from_port: str
    to_module: str
    to_port: str
    conduit_diameter_mm: float = 6.5
    connector_ball_diameter_mm: Optional[float] = None
    min_bend_radius_mm: float = 6.0
    min_wall_mm: float = 2.0
    teardrop_roof: bool = True
    max_cable_length_mm: Optional[float] = None
    waypoints: Optional[List[Tuple[float, float, float]]] = None


class MechatronicsCoDesigner:
    """
    End-to-end CAD co-design & verification orchestrator for a motorized/illuminated
    CyberBrick or EmberCore prop enclosure.
    """

    def __init__(
        self,
        project_id: str,
        title: str,
        ecosystem: str = "cyberbrick",
        remote_mode: str = "ZK004",
    ) -> None:
        self.project_id = project_id
        self.title = title
        self.ecosystem = ecosystem.strip().lower()
        self.remote_mode = remote_mode
        self.modules: Dict[str, PlacedModule] = {}
        self.module_roles: Dict[str, str] = {}
        self.wire_requests: List[WireRequest] = []
        self.extra_keepouts: Dict[str, mf.Manifold] = {}
        self.controls: List[ControlMapping] = []
        self.companion_parts: List[Tuple[str, mf.Manifold, str]] = []  # (name, manifold, preset)

    def add_module(
        self,
        module_id: str,
        sku: str,
        center_xyz: Tuple[float, float, float],
        *,
        role: str = "",
        rot_deg: Tuple[float, float, float] = (0.0, 0.0, 0.0),
        insertion_dir: Optional[str] = None,
        insertion_distance_mm: float = 35.0,
        peaked_ceiling: bool = False,
    ) -> PlacedModule:
        spec = get_hardware_spec(sku)
        pm = PlacedModule(
            module_id=module_id,
            sku=spec.sku,
            center_xyz=center_xyz,
            rot_deg=rot_deg,
            insertion_dir=insertion_dir,
            insertion_distance_mm=insertion_distance_mm,
            peaked_ceiling=peaked_ceiling,
        )
        self.modules[module_id] = pm
        self.module_roles[module_id] = role or spec.name
        return pm

    def add_keepout(self, name: str, solid: mf.Manifold) -> None:
        self.extra_keepouts[name] = solid

    def add_wire(
        self,
        name: str,
        from_module: str,
        from_port: str,
        to_module: str,
        to_port: str,
        *,
        conduit_diameter_mm: float = 6.5,
        connector_ball_diameter_mm: Optional[float] = None,
        min_bend_radius_mm: float = 6.0,
        min_wall_mm: float = 2.0,
        teardrop_roof: bool = True,
        max_cable_length_mm: Optional[float] = None,
        waypoints: Optional[List[Tuple[float, float, float]]] = None,
    ) -> None:
        self.wire_requests.append(
            WireRequest(
                name=name,
                from_module=from_module,
                from_port=from_port,
                to_module=to_module,
                to_port=to_port,
                conduit_diameter_mm=conduit_diameter_mm,
                connector_ball_diameter_mm=connector_ball_diameter_mm,
                min_bend_radius_mm=min_bend_radius_mm,
                min_wall_mm=min_wall_mm,
                teardrop_roof=teardrop_roof,
                max_cable_length_mm=max_cable_length_mm,
                waypoints=waypoints,
            )
        )

    def add_control(self, mapping: ControlMapping) -> None:
        self.controls.append(mapping)

    def add_diffuser_sleeve(
        self,
        name: str,
        outer_radius_mm: float,
        height_mm: float,
        wall_mm: float = EMBERCORE_DIFFUSER_WALL_MM,
        sides: int = 48,
    ) -> mf.Manifold:
        diff = build_concentric_diffuser_sleeve(
            outer_radius_mm=outer_radius_mm,
            height_mm=height_mm,
            wall_mm=wall_mm,
            sides=sides,
        )
        self.companion_parts.append((name, diff, "petg_diffuser_nobrim"))
        return diff

    def check_module_pair_collisions(self) -> Dict[str, Any]:
        """Verify 0.0 mm^3 collision between all placed physical hardware solids & extra keepouts."""
        ids = list(self.modules.keys())
        solids = {mid: self.modules[mid].world_nominal_solid() for mid in ids}
        overlaps: Dict[str, float] = {}
        max_ov = 0.0
        for i in range(len(ids)):
            for j in range(i + 1, len(ids)):
                vol = float((solids[ids[i]] ^ solids[ids[j]]).volume())
                if vol > 1e-4:
                    overlaps[f"{ids[i]}_vs_{ids[j]}"] = round(vol, 4)
                    max_ov = max(max_ov, vol)
        for kname, ksolid in self.extra_keepouts.items():
            for mid, msolid in solids.items():
                vol = float((ksolid ^ msolid).volume())
                if vol > 1e-4:
                    overlaps[f"{mid}_vs_{kname}"] = round(vol, 4)
                    max_ov = max(max_ov, vol)
        return {"zero_overlap": max_ov <= 1e-4, "max_overlap_mm3": round(max_ov, 4), "overlaps": overlaps}

    def build(
        self,
        host_shell: mf.Manifold,
        out_dir: Path,
        *,
        add_maker_mark: bool = True,
        mark_width_mm: float = 22.0,
        mark_center_xy: Tuple[float, float] = (0.0, 0.0),
        run_bambu_slicer: bool = True,
        render_plate_audit_3d: bool = False,
        min_required_wall_mm: float = 1.6,
        router_fn=route_conduit,
    ) -> Dict[str, Any]:
        """
        Full co-design build & ground-truth verification pipeline:
          1. Check pairwise hardware keep-out overlap (0.0 mm^3).
          2. Route all 3D smooth teardrop conduits between module ports.
          3. Boolean-subtract all pockets, service corridors, plug reliefs, and conduits.
          4. Deboss official `COSPLAY / DAD 3D` Armorer's Shield (>= 20 mm) on flat Z=0 base.
          5. Export watertight STLs (`0/0/1`) and reload from disk for ground-truth physics checks:
             - Hardware nominal keep-out clearance (`0.0 mm^3`)
             - Service-insertion & plug clearance (`0.0 mm^3`)
             - Virtual-Ball continuous sweep collision (`0.0 mm^3`) & radial raycast wall thickness (`>= 1.6 mm`)
          6. Pack native Bambu Studio `.3mf` (`0.20mm Standard @BBL P2S`, `enable_support=0`)
             and run `plate_audit` + real Bambu Studio CLI `bambu_slice_qa`.
          7. Generate validated CyberBrick `.json`, MicroPython `boot.py` `.zip` bundle, and
             `1920x1080` Control Layout & Wiring Diagram PNG.
        """
        out_dir = Path(out_dir)
        out_dir.mkdir(parents=True, exist_ok=True)

        # Ground host shell at Z = 0
        bb_h = host_shell.bounding_box()
        if abs(float(bb_h[2])) > 1e-4:
            host_shell = host_shell.translate([0.0, 0.0, -float(bb_h[2])])

        pair_check = self.check_module_pair_collisions()

        # Build shared 3D SDF routing field from (host_shell - ALL module cutters - extra keepouts)
        # and update it incrementally after each conduit so conduits NEVER graze pockets OR each other!
        base_obstacles = [pm.world_full_cutter() for pm in self.modules.values()] + list(self.extra_keepouts.values())
        space_field = ConduitSpaceField(host_shell, obstacles=base_obstacles)

        routed_conduits: List[RoutedConduit] = []
        conduit_solids: List[mf.Manifold] = []
        for wr in self.wire_requests:
            p_start = self.modules[wr.from_module].world_port(wr.from_port)
            p_end = self.modules[wr.to_module].world_port(wr.to_port)
            d_ball = (
                float(wr.connector_ball_diameter_mm)
                if wr.connector_ball_diameter_mm is not None
                else max(float(p_start["connector_diameter_mm"]), float(p_end["connector_diameter_mm"]))
            )
            max_len = wr.max_cable_length_mm
            if max_len is None:
                max_len = min(float(p_start["max_wire_len_mm"]), float(p_end["max_wire_len_mm"]))

            cspec = ConduitSpec(
                name=wr.name,
                start=PortEndpoint(
                    module_id=wr.from_module,
                    port_name=wr.from_port,
                    pos=p_start["pos"],
                    normal=p_start["normal"],
                    connector_type=p_start["connector_type"],
                    connector_diameter_mm=p_start["connector_diameter_mm"],
                    max_wire_len_mm=p_start["max_wire_len_mm"],
                    signal_kind=p_start["signal_kind"],
                ),
                end=PortEndpoint(
                    module_id=wr.to_module,
                    port_name=wr.to_port,
                    pos=p_end["pos"],
                    normal=p_end["normal"],
                    connector_type=p_end["connector_type"],
                    connector_diameter_mm=p_end["connector_diameter_mm"],
                    max_wire_len_mm=p_end["max_wire_len_mm"],
                    signal_kind=p_end["signal_kind"],
                ),
                conduit_diameter_mm=wr.conduit_diameter_mm,
                connector_ball_diameter_mm=d_ball,
                min_bend_radius_mm=wr.min_bend_radius_mm,
                min_wall_mm=wr.min_wall_mm,
                teardrop_roof=wr.teardrop_roof,
                max_cable_length_mm=max_len,
                waypoints=wr.waypoints,
                signal_kind=p_start["signal_kind"],
            )
            rc = router_fn(cspec, host_shell=host_shell, space_field=space_field)
            routed_conduits.append(rc)
            conduit_solids.append(rc.solid)
            # Incrementally register carved conduit in SDF so subsequent conduits maintain >=2.0mm wall!
            space_field.add_carved_obstacle(rc.solid)

        # Boolean subtract all hardware pockets + service corridors + plug reliefs + conduits
        all_cutters: List[mf.Manifold] = [pm.world_full_cutter() for pm in self.modules.values()] + conduit_solids
        cutter_union = mf.Manifold.batch_boolean(all_cutters, mf.OpType.Add) if len(all_cutters) > 1 else all_cutters[0]
        carved = host_shell - cutter_union

        # Keep single largest solid body grounded at Z=0
        comps = carved.decompose()
        if len(comps) > 1:
            comps.sort(key=lambda c: abs(float(c.volume())), reverse=True)
            carved = comps[0]
        bb_c = carved.bounding_box()
        if abs(float(bb_c[2])) > 1e-4:
            carved = carved.translate([0.0, 0.0, -float(bb_c[2])])

        # Embed official full Primary Armorer's Shield (`COSPLAY / DAD 3D`, >= 20 mm; NEVER CD3D!)
        mark_holes = 0
        if add_maker_mark:
            if mark_width_mm < 20.0:
                raise ValueError(f"Studio policy: Primary Shield width must be >= 20.0 mm (got {mark_width_mm})")
            carved = apply_foundry_mark_to_flat_face(
                carved,
                center_xyz=(float(mark_center_xy[0]), float(mark_center_xy[1]), 0.0),
                face_normal="-z",
                shield_width_mm=float(mark_width_mm),
                max_depth_mm=0.68,
                grid_step_mm=0.18,
            )
            mark_holes = bambu_slice_qa.count_underside_mark_holes(carved, z_probe=0.15)

        # Export enclosure STL & verify watertightness (`0/0/1`)
        enc_stl = out_dir / f"{self.project_id}_Enclosure.stl"
        export_watertight_stl(carved, enc_stl, keep_largest_island=True, ground_z=True)
        enc_topo = audit_stl_watertight(enc_stl)
        enc_tm = trimesh.load(str(enc_stl), force="mesh")
        enc_islands = int(len(enc_tm.split(only_watertight=False)))
        enc_watertight = bool(
            enc_topo["open_edges"] == 0 and enc_topo["nonmanifold_edges"] == 0 and enc_islands == 1
        )

        # Export companion parts (e.g. 1.64 mm concentric optical diffuser sleeves)
        part_reports: List[Dict[str, Any]] = [
            {
                "name": f"{self.project_id}_Enclosure",
                "stl": str(enc_stl),
                "preset": "zero_support",
                "open_edges": int(enc_topo["open_edges"]),
                "nonmanifold_edges": int(enc_topo["nonmanifold_edges"]),
                "islands": enc_islands,
                "watertight_001": enc_watertight,
                "extents_mm": [round(float(x), 2) for x in enc_tm.extents],
                "mark_holes": mark_holes,
            }
        ]
        for cname, cmf, cpreset in self.companion_parts:
            cstl = out_dir / f"{self.project_id}_{cname}.stl"
            export_watertight_stl(cmf, cstl, keep_largest_island=True, ground_z=True)
            ctopo = audit_stl_watertight(cstl)
            ctm = trimesh.load(str(cstl), force="mesh")
            cislands = int(len(ctm.split(only_watertight=False)))
            cwt = bool(ctopo["open_edges"] == 0 and ctopo["nonmanifold_edges"] == 0 and cislands == 1)
            part_reports.append(
                {
                    "name": f"{self.project_id}_{cname}",
                    "stl": str(cstl),
                    "preset": cpreset,
                    "open_edges": int(ctopo["open_edges"]),
                    "nonmanifold_edges": int(ctopo["nonmanifold_edges"]),
                    "islands": cislands,
                    "watertight_001": cwt,
                    "extents_mm": [round(float(x), 2) for x in ctm.extents],
                }
            )

        # Reload exported enclosure STL from disk for ground-truth physics audits!
        carved_reloaded = mf.Manifold(
            mf.Mesh(
                vert_properties=np.ascontiguousarray(enc_tm.vertices, dtype=np.float32),
                tri_verts=np.ascontiguousarray(enc_tm.faces, dtype=np.uint32),
            )
        )

        # Check hardware keepout + physical nominal service-insertion sweep + plug clearance against disk STL
        hw_clear_report: Dict[str, Any] = {}
        max_hw_clash = 0.0
        max_ins_clash = 0.0
        for mid, pm in self.modules.items():
            nom_clash = float((carved_reloaded ^ pm.world_nominal_solid()).volume())
            ins_clash = float((carved_reloaded ^ pm.world_nominal_insertion_sweep()).volume())
            plug_s = pm.world_plug_clearance_solid()
            plug_clash = float((carved_reloaded ^ plug_s).volume()) if plug_s is not None else 0.0
            max_hw_clash = max(max_hw_clash, nom_clash)
            max_ins_clash = max(max_ins_clash, ins_clash, plug_clash)
            hw_clear_report[mid] = {
                "sku": pm.sku,
                "nominal_clash_mm3": round(nom_clash, 4),
                "insertion_clash_mm3": round(ins_clash, 4),
                "plug_clash_mm3": round(plug_clash, 4),
                "passed": bool(nom_clash <= 1e-4 and ins_clash <= 1e-3 and plug_clash <= 0.05),
            }

        # Ground-truth Virtual-Ball Passability & Wall Thickness audit on EVERY routed conduit!
        vb_audits: List[VirtualBallAudit] = []
        for rc in routed_conduits:
            aud = verify_virtual_ball_passability(
                enc_tm,
                rc,
                host_shell_mesh=host_shell,
                min_required_wall_mm=min_required_wall_mm,
            )
            vb_audits.append(aud)

        # Pack native Bambu Studio .3mf (`0.20mm Standard @BBL P2S`, zero supports)
        # Group by material/filament (opaque enclosure on Plate 1, translucent 1.64mm diffuser on Plate 2!)
        opaque_objs = []
        diffuser_objs = []
        for pr in part_reports:
            ov = dict(pack_3mf.PLATE_PRESETS.get(pr["preset"], pack_3mf.PLATE_PRESETS["zero_support"]))
            if "diffuser" in pr["preset"]:
                diffuser_objs.append((Path(pr["stl"]), pr["name"], 128.0, 128.0, ov, 2, "#FF9A2E"))
            else:
                opaque_objs.append((Path(pr["stl"]), pr["name"], 128.0, 128.0, ov, 1, "#2B303A"))

        plates_spec = []
        if opaque_objs:
            plates_spec.append((f"Plate 1 - {self.project_id} Enclosure", "#2B303A", 1, opaque_objs))
        if diffuser_objs:
            plates_spec.append((f"Plate {len(plates_spec) + 1} - {self.project_id} 1.64mm Optical Diffuser", "#FF9A2E", 2, diffuser_objs))

        out_3mf = out_dir / f"{self.project_id}_Bambu_P2S.3mf"
        pack_3mf.pack_plates(
            plates=plates_spec,
            filaments=["#2B303A", "#FF9A2E"],
            out_path=out_3mf,
            title=self.title,
            run_audit=False,
            quality="standard_020",
            project_overrides={"enable_support": "0"},
        )

        # Run plate_audit + real Bambu Studio CLI slicer QA (`bambu_slice_qa` via `acquire_bambu_cli_lock`!)
        pa_rep = plate_audit.audit_3mf(
            out_3mf,
            out_dir=out_dir,
            render_3d=render_plate_audit_3d,
            run_slicer_qa=False,
        )
        slicer_rep: Dict[str, Any] = {"skipped": True, "ok": True, "plates_checked": 0, "warnings": []}
        if run_bambu_slicer:
            import subprocess as _sp
            for _attempt in range(3):
                try:
                    slicer_rep = bambu_slice_qa.audit_3mf_bambu_warnings(out_3mf, plate=0, timeout=110, retries=1)
                    break
                except _sp.TimeoutExpired:
                    slicer_rep = {
                        "ok": False,
                        "slicer_error": True,
                        "plates_checked": 0,
                        "warnings": [{"plate": 0, "warning_message": "SLICER_TIMEOUT"}],
                    }

        # Generate CyberBrick JSON + MicroPython bundle + 1920x1080 Control/Wiring Diagram PNG
        min_wall_obs = min((a.min_remaining_wall_mm for a in vb_audits), default=2.0)
        min_bend_obs = min((a.min_bend_radius_mm for a in vb_audits), default=6.0)
        doc = MechatronicsProjectDoc(
            project_id=self.project_id,
            title=self.title,
            ecosystem=self.ecosystem,
            modules=[
                ManifestModule(module_id=mid, sku=pm.sku, role=self.module_roles[mid], qty=1)
                for mid, pm in self.modules.items()
            ],
            wires=[
                WireRouteDoc(
                    name=rc.spec.name,
                    from_module=rc.spec.start.module_id,
                    from_port=rc.spec.start.port_name,
                    to_module=rc.spec.end.module_id,
                    to_port=rc.spec.end.port_name,
                    signal_kind=rc.spec.signal_kind,
                    connector_type=rc.spec.start.connector_type,
                    conduit_diameter_mm=rc.spec.conduit_diameter_mm,
                    connector_ball_diameter_mm=rc.spec.connector_ball_diameter_mm,
                    routed_length_mm=rc.length_mm,
                    min_bend_radius_mm=aud.min_bend_radius_mm,
                    min_wall_mm=aud.min_remaining_wall_mm,
                    virtual_ball_pass=aud.passed,
                )
                for rc, aud in zip(routed_conduits, vb_audits)
            ],
            controls=list(self.controls),
            remote_mode=self.remote_mode,
            min_wall_mm=min_wall_obs,
            min_bend_radius_mm=min_bend_obs,
        )

        cb_cfg = build_cyberbrick_json_config(doc)
        json_path = out_dir / f"{self.project_id}_config.json"
        json_path.write_text(json.dumps(cb_cfg, indent=2), encoding="utf-8")
        json_val = (
            validate_cyberbrick_json_official(cb_cfg)
            if self.ecosystem == "cyberbrick"
            else {"passed": True, "used_official_parser": False, "ecosystem": "embercore"}
        )

        mp_zip_path = out_dir / f"{self.project_id}_micropython.zip"
        mp_rep = generate_micropython_bundle(doc, cb_cfg, mp_zip_path)

        diag_png_path = out_dir / f"{self.project_id}_wiring_control_1920x1080.png"
        diag_rep = render_wiring_and_control_diagram(doc, diag_png_path)

        report = {
            "project_id": self.project_id,
            "title": self.title,
            "ecosystem": self.ecosystem,
            "out_dir": str(out_dir),
            "parts": part_reports,
            "enclosure_watertight_001": enc_watertight,
            "all_parts_watertight_001": all(p["watertight_001"] for p in part_reports),
            "mark_holes": mark_holes,
            "module_pair_check": pair_check,
            "hardware_clearance": hw_clear_report,
            "max_keepout_overlap_mm3": round(max(pair_check["max_overlap_mm3"], max_hw_clash), 4),
            "max_insertion_or_plug_clash_mm3": round(max_ins_clash, 4),
            "virtual_ball_audits": [a.__dict__ for a in vb_audits],
            "all_virtual_ball_pass": all(a.passed for a in vb_audits),
            "threemf_path": str(out_3mf),
            "plate_audit_passed": bool(pa_rep.get("passed", False)),
            "plate_audit": pa_rep,
            "bambu_slicer_qa": slicer_rep,
            "json_path": str(json_path),
            "json_validation": json_val,
            "micropython_bundle": mp_rep,
            "diagram_validation": diag_rep,
            "bom": compute_makers_supply_bom(doc),
        }
        (out_dir / f"{self.project_id}_qa_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
        return report


def main(argv: Optional[List[str]] = None) -> int:
    import argparse

    try:
        from .hardware_envelopes import list_hardware_skus, verify_catalog_against_official_drive_stls, verify_usbc_clearance_compliance
    except ImportError:
        from hardware_envelopes import list_hardware_skus, verify_catalog_against_official_drive_stls, verify_usbc_clearance_compliance

    ap = argparse.ArgumentParser(
        prog="mechatronics_router",
        description="CyberBrick & EmberCore Mechatronics CAD Co-Design & Virtual-Ball Wire-Conduit Router CLI",
    )
    ap.add_argument("--list-skus", action="store_true", help="List all supported CyberBrick & EmberCore hardware SKUs")
    ap.add_argument("--verify-catalog", action="store_true", help="Verify hardware envelopes against official Drive STLs & USB-C rules")
    args = ap.parse_args(argv)

    if args.list_skus:
        print(json.dumps({"cyberbrick": list_hardware_skus("cyberbrick"), "embercore": list_hardware_skus("embercore")}, indent=2))
        return 0
    if args.verify_catalog:
        print(json.dumps({"drive_stls": verify_catalog_against_official_drive_stls(), "usbc": verify_usbc_clearance_compliance()}, indent=2))
        return 0
    ap.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

