#!/usr/bin/env python3
"""
AutoLab V4 Mechanisms — GPU-Locked Multi-Material Cycles Studio Renderer (`mech_render.py`)
===========================================================================================
Strictly obeys parallel multi-GPU-chat isolation:
  - Acquires cross-process Windows file lock `tempfile.gettempdir()/cd3d_blender_gpu.lock`
    BEFORE spawning Blender OPTIX and ALWAYS releases it inside `finally:`.
  - Runs ONE headless Blender 5.2 OPTIX process per batch at `<= 40` dev samples.
  - Supports multi-material sub-bodies per manifest (`aged_bronze`, `wrought_iron`,
    `antique_brass`, `blued_steel`, `forged_steel`, `embercore_glow`, `ruby_jewel`,
    `matte_clay`, `cutaway_clay_inner`, `copper_patina`).
  - Produces crisp 4-panel Dual-State Audit Sheets (`CLOSED HERO | OPEN/ARTICULATED HERO |
    HONEST MATTE CLAY | EXPLODED/CUTAWAY CLAY`) + standalone Pro/Flash confirmation plates!
"""

from __future__ import annotations

import ctypes
import json
import os
import subprocess
import tempfile
import time
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

def _get_blender_exe() -> str:
    from cosplaydad.config import find_blender_exe

    return find_blender_exe()

GPU_LOCK_PATH = Path(tempfile.gettempdir()) / "cd3d_blender_gpu.lock"


def _pid_alive_windows(pid: int) -> bool:
    if pid <= 0:
        return False
    if os.name != "nt":
        try:
            os.kill(pid, 0)
            return True
        except OSError:
            return False
    PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
    STILL_ACTIVE = 259
    handle = ctypes.windll.kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, int(pid))
    if not handle:
        return False
    try:
        code = ctypes.c_ulong(0)
        ok = ctypes.windll.kernel32.GetExitCodeProcess(handle, ctypes.byref(code))
        return bool(ok) and int(code.value) == STILL_ACTIVE
    finally:
        ctypes.windll.kernel32.CloseHandle(handle)


@contextmanager
def blender_gpu_lock(timeout_s: float = 900.0, poll_s: float = 1.5):
    """Cross-process exclusive lock around `cd3d_blender_gpu.lock` compatible with both `O_EXCL` & `msvcrt` siblings."""
    t0 = time.time()
    waited = False
    lock_fh = None
    while True:
        try:
            fd = os.open(str(GPU_LOCK_PATH), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            payload = f"{os.getpid()}|{time.time():.3f}|autolab_v4_mechanisms\n".encode("utf-8")
            os.write(fd, payload)
            os.close(fd)
            if waited:
                print(f"[GPU-LOCK] Acquired after {time.time() - t0:.1f}s wait.", flush=True)
            break
        except FileExistsError:
            if not waited:
                print(f"[GPU-LOCK] Waiting for {GPU_LOCK_PATH} ...", flush=True)
                waited = True
            # Respect BOTH live PID locks AND live msvcrt OS byte-range locks from sibling AutoLab chats!
            try:
                raw = GPU_LOCK_PATH.read_text(encoding="utf-8", errors="ignore").strip()
                first_tok = raw.split("|", 1)[0].strip() if raw else ""
                age = time.time() - GPU_LOCK_PATH.stat().st_mtime
                if first_tok.isdigit():
                    if age > 300.0 and not _pid_alive_windows(int(first_tok)):
                        print(f"[GPU-LOCK] Removing stale lock from dead PID {first_tok} (age {age:.0f}s)", flush=True)
                        GPU_LOCK_PATH.unlink(missing_ok=True)
                        continue
                elif not raw and age > 10.0 and os.name == "nt":
                    # 0-byte file from an `msvcrt.locking` sibling — acquire OS byte-range lock cleanly!
                    import msvcrt
                    fh = open(GPU_LOCK_PATH, "r+b")
                    try:
                        msvcrt.locking(fh.fileno(), msvcrt.LK_NBLCK, 1)
                        fh.seek(0)
                        fh.write(f"{os.getpid()}|{time.time():.3f}|autolab_v4_mechanisms\n".encode("utf-8"))
                        fh.flush()
                        lock_fh = fh
                        if waited:
                            print(f"[GPU-LOCK] Acquired msvcrt lock after {time.time() - t0:.1f}s wait.", flush=True)
                        break
                    except OSError:
                        fh.close()
            except OSError:
                pass
            if time.time() - t0 > timeout_s:
                raise TimeoutError(f"Timed out waiting for GPU lock after {timeout_s}s: {GPU_LOCK_PATH}")
            time.sleep(poll_s)
    try:
        yield
    finally:
        if lock_fh is not None:
            try:
                import msvcrt
                lock_fh.seek(0)
                lock_fh.truncate(0)
                lock_fh.flush()
                msvcrt.locking(lock_fh.fileno(), msvcrt.LK_UNLCK, 1)
            except OSError:
                pass
            try:
                lock_fh.close()
            except OSError:
                pass
        try:
            GPU_LOCK_PATH.unlink(missing_ok=True)
        except OSError:
            pass


# ==============================================================================
# BLENDER-SIDE MULTI-MATERIAL CYCLES RENDERER (NO PIL IMPORTS!)
# ==============================================================================
def _blender_make_material(bpy, kind: str, ao_dist: float = 12.0):
    mat = bpy.data.materials.new(name=f"Mech_{kind}")
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    if not bsdf:
        return mat

    def _forged_metal(
        col_crevice,
        col_crest,
        metallic: float,
        r_min: float,
        r_max: float,
        bump_str: float = 0.08,
        vor_scale: float = 0.14,
        noise_scale: float = 0.035,
        dist: float = ao_dist,
        pat_mult: float = 0.28,
        edge_wear: float = 0.34,
        lathe_aniso: bool = False,
        fine_pit_scale: float = 0.65,
        ao_power: float = 2.25,
    ):
        # 3-TIER WETA WORKSHOP MUSEUM PHYSICAL WEATHERING STACK (object coordinates are in mm!):
        #   Tier 1: Macro oil/soot/heat patina blotches (`Scale ~ 0.025..0.045` = 25-40 mm physical patina!)
        #   Tier 2: Hand-hammered planishing facets (`Voronoi SMOOTH_F1 Scale ~ 0.08..0.14`) OR Radial Lathe Turning (`Wave RINGS` + Anisotropic!)
        #   Tier 3: Tight crevice AO soot (`ao_power=2.25`) + Burnished raised-crest Pointiness edge wear & roughness drop!
        ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
        ao.samples = 14
        ao.inputs["Distance"].default_value = dist
        ao_pow = nt.nodes.new("ShaderNodeMath")
        ao_pow.operation = "POWER"
        ao_pow.inputs[1].default_value = ao_power
        nt.links.new(ao.outputs["AO"], ao_pow.inputs[0])

        tex_c = nt.nodes.new("ShaderNodeTexCoord")
        # Macro patina blotches (25-40 mm regional variation across plates, flutes, bezels)
        macro_n = nt.nodes.new("ShaderNodeTexNoise")
        macro_n.inputs["Scale"].default_value = noise_scale
        macro_n.inputs["Detail"].default_value = 6.0
        macro_n.inputs["Roughness"].default_value = 0.65
        nt.links.new(tex_c.outputs["Object"], macro_n.inputs["Vector"])

        # Fine cast/forge micro-grain pitting (`~1.5 mm` tactile grit)
        fine_n = nt.nodes.new("ShaderNodeTexNoise")
        fine_n.inputs["Scale"].default_value = fine_pit_scale
        fine_n.inputs["Detail"].default_value = 8.0
        fine_n.inputs["Roughness"].default_value = 0.72
        nt.links.new(tex_c.outputs["Object"], fine_n.inputs["Vector"])

        # Hand-hammered armor planishing facets OR Radial horological lathe-turned rings
        if lathe_aniso:
            lathe = nt.nodes.new("ShaderNodeTexWave")
            lathe.wave_type = "RINGS"
            lathe.rings_direction = "Z"
            lathe.wave_profile = "SIN"
            lathe.inputs["Scale"].default_value = 5.2
            lathe.inputs["Distortion"].default_value = 0.22
            lathe.inputs["Detail"].default_value = 3.0
            nt.links.new(tex_c.outputs["Object"], lathe.inputs["Vector"])
            surf_node = lathe.outputs["Fac"]
            if "Anisotropic" in bsdf.inputs:
                bsdf.inputs["Anisotropic"].default_value = 0.72
        else:
            vor = nt.nodes.new("ShaderNodeTexVoronoi")
            vor.feature = "SMOOTH_F1"
            vor.inputs["Scale"].default_value = vor_scale
            vor.inputs["Randomness"].default_value = 0.88
            nt.links.new(tex_c.outputs["Object"], vor.inputs["Vector"])
            surf_node = vor.outputs["Distance"]

        # Steep AO crevice darkening (soot/oil/oxide trapped deep in flutes, bezel ticks, roof seams & rivet pockets!)
        mix_ao = nt.nodes.new("ShaderNodeMix")
        mix_ao.data_type = "RGBA"
        mix_ao.inputs["A"].default_value = col_crevice
        mix_ao.inputs["B"].default_value = col_crest
        nt.links.new(ao_pow.outputs["Value"], mix_ao.inputs["Factor"])

        # Macro oil/oxidation patina breakup across broad surfaces
        pat_map = nt.nodes.new("ShaderNodeMapRange")
        pat_map.clamp = True
        pat_map.inputs["From Min"].default_value = 0.34
        pat_map.inputs["From Max"].default_value = 0.72
        pat_map.inputs["To Min"].default_value = 0.0
        pat_map.inputs["To Max"].default_value = pat_mult
        nt.links.new(macro_n.outputs["Fac"], pat_map.inputs["Value"])

        mix_pat = nt.nodes.new("ShaderNodeMix")
        mix_pat.data_type = "RGBA"
        nt.links.new(mix_ao.outputs["Result"], mix_pat.inputs["A"])
        mix_pat.inputs["B"].default_value = col_crevice
        nt.links.new(pat_map.outputs["Result"], mix_pat.inputs["Factor"])

        # Sharp Pointiness burnished edge wear on raised flute arrises, chamfers, bezel lips & rivets!
        geom = nt.nodes.new("ShaderNodeNewGeometry")
        ep_map = nt.nodes.new("ShaderNodeMapRange")
        ep_map.clamp = True
        ep_map.inputs["From Min"].default_value = 0.503
        ep_map.inputs["From Max"].default_value = 0.568
        ep_map.inputs["To Min"].default_value = 0.0
        ep_map.inputs["To Max"].default_value = edge_wear
        nt.links.new(geom.outputs["Pointiness"], ep_map.inputs["Value"])

        if edge_wear > 0.01:
            mix_ew = nt.nodes.new("ShaderNodeMix")
            mix_ew.data_type = "RGBA"
            nt.links.new(mix_pat.outputs["Result"], mix_ew.inputs["A"])
            # Subtle physically authentic burnished crest wear (ZERO neon yellow-gold CG curvature stripes!)
            mix_ew.inputs["B"].default_value = (
                min(1.0, col_crest[0] * 1.24 + 0.022),
                min(1.0, col_crest[1] * 1.22 + 0.020),
                min(1.0, col_crest[2] * 1.18 + 0.018),
                1.0,
            )
            nt.links.new(ep_map.outputs["Result"], mix_ew.inputs["Factor"])
            nt.links.new(mix_ew.outputs["Result"], bsdf.inputs["Base Color"])
        else:
            nt.links.new(mix_pat.outputs["Result"], bsdf.inputs["Base Color"])

        # Physically grounded multi-scale roughness: crevices rougher (soot/scale), macro patina patchy, worn crests smoother!
        r_macro = nt.nodes.new("ShaderNodeMapRange")
        r_macro.clamp = True
        r_macro.inputs["From Min"].default_value = 0.28
        r_macro.inputs["From Max"].default_value = 0.74
        r_macro.inputs["To Min"].default_value = r_min
        r_macro.inputs["To Max"].default_value = r_max
        nt.links.new(macro_n.outputs["Fac"], r_macro.inputs["Value"])

        # Darkened crevices get matte soot/oxide roughness (+0.18); burnished edges polish down (-0.12)
        r_ao = nt.nodes.new("ShaderNodeMapRange")
        r_ao.clamp = True
        r_ao.inputs["From Min"].default_value = 0.0
        r_ao.inputs["From Max"].default_value = 1.0
        r_ao.inputs["To Min"].default_value = min(0.88, r_max + 0.22)
        r_ao.inputs["To Max"].default_value = r_min
        nt.links.new(ao_pow.outputs["Value"], r_ao.inputs["Value"])

        r_blend = nt.nodes.new("ShaderNodeMix")
        r_blend.data_type = "FLOAT"
        r_blend.inputs["Factor"].default_value = 0.45
        nt.links.new(r_macro.outputs["Result"], r_blend.inputs["A"])
        nt.links.new(r_ao.outputs["Result"], r_blend.inputs["B"])

        r_edge_pol = nt.nodes.new("ShaderNodeMix")
        r_edge_pol.data_type = "FLOAT"
        nt.links.new(r_blend.outputs["Result"], r_edge_pol.inputs["A"])
        r_edge_pol.inputs["B"].default_value = max(0.10, r_min * 0.65)
        nt.links.new(ep_map.outputs["Result"], r_edge_pol.inputs["Factor"])
        nt.links.new(r_edge_pol.outputs["Result"], bsdf.inputs["Roughness"])
        bsdf.inputs["Metallic"].default_value = metallic

        # Crisp micro-bevel (`0.11 mm`) + tactile multi-frequency hammered/lathe/cast bump
        bev = nt.nodes.new("ShaderNodeBevel")
        bev.samples = 4
        bev.inputs["Radius"].default_value = 0.11
        if bump_str > 0.001:
            mix_b = nt.nodes.new("ShaderNodeMath")
            mix_b.operation = "MULTIPLY_ADD"
            mix_b.inputs[1].default_value = 0.72 if not lathe_aniso else 0.80
            nt.links.new(surf_node, mix_b.inputs[0])
            fine_w = nt.nodes.new("ShaderNodeMath")
            fine_w.operation = "MULTIPLY"
            fine_w.inputs[1].default_value = 0.35 if not lathe_aniso else 0.16
            nt.links.new(fine_n.outputs["Fac"], fine_w.inputs[0])
            nt.links.new(fine_w.outputs["Value"], mix_b.inputs[2])
            # Bold physical micro-bump (1.6-2.4 mm physical relief distance so hammered planishing & cast grain survive OIDN crystal-clear!)
            bump = nt.nodes.new("ShaderNodeBump")
            bump.inputs["Strength"].default_value = bump_str
            bump.inputs["Distance"].default_value = 1.85 if not lathe_aniso else 0.28
            nt.links.new(mix_b.outputs["Value"], bump.inputs["Height"])
            nt.links.new(bev.outputs["Normal"], bump.inputs["Normal"])
            nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
        else:
            nt.links.new(bev.outputs["Normal"], bsdf.inputs["Normal"])

    def _ao_mix(col_crevice, col_crest, metallic: float, roughness: float, dist: float = ao_dist):
        ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
        ao.samples = 8
        ao.inputs["Distance"].default_value = dist
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.inputs["A"].default_value = col_crevice
        mix.inputs["B"].default_value = col_crest
        nt.links.new(ao.outputs["AO"], mix.inputs["Factor"])
        nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
        bsdf.inputs["Metallic"].default_value = metallic
        bsdf.inputs["Roughness"].default_value = roughness

    if kind == "wrought_iron":
        # Authentic museum oil-rubbed cast-iron/weathered-bronze: rich mid-dark patina with warm cast micro-pitting, soot crevices & burnished pewter-bronze edge wear (ZERO crushed near-black silhouette!)
        _forged_metal((0.004, 0.004, 0.0035, 1.0), (0.145, 0.132, 0.114, 1.0), metallic=0.84, r_min=0.32, r_max=0.74, bump_str=0.66, vor_scale=0.17, noise_scale=0.032, dist=11.5, pat_mult=0.52, edge_wear=0.52, fine_pit_scale=1.40, ao_power=2.75)
    elif kind == "slate_iron_bronze":
        # Cool oil-rubbed dark cast slate-iron museum pedestal patina contrasting cleanly against warm champagne antique brass (M2 Panel 1!)
        _forged_metal((0.003, 0.0035, 0.004, 1.0), (0.098, 0.100, 0.105, 1.0), metallic=0.86, r_min=0.30, r_max=0.66, bump_str=0.52, vor_scale=0.18, noise_scale=0.034, dist=10.5, pat_mult=0.46, edge_wear=0.48, fine_pit_scale=1.35, ao_power=2.85)
    elif kind == "dark_cast_bronze":
        # Deep oil-rubbed museum antique bronze with foundry micro-grain, blackened umber crevices & warm burnished highlights!
        _forged_metal((0.005, 0.0035, 0.002, 1.0), (0.172, 0.134, 0.086, 1.0), metallic=0.88, r_min=0.26, r_max=0.62, bump_str=0.44, vor_scale=0.18, noise_scale=0.032, dist=10.0, pat_mult=0.44, edge_wear=0.44, fine_pit_scale=1.20, ao_power=2.85)
    elif kind == "aged_bronze":
        # Tarnished antique museum bronze/latten (deep umber crevices, rich burnished bronze-gold highlights — ZERO flat mustard plastic!)
        _forged_metal((0.005, 0.003, 0.001, 1.0), (0.255, 0.175, 0.072, 1.0), metallic=0.93, r_min=0.18, r_max=0.54, bump_str=0.32, vor_scale=0.18, noise_scale=0.034, dist=9.5, pat_mult=0.44, edge_wear=0.44, fine_pit_scale=1.10, ao_power=3.15)
    elif kind == "antique_brass":
        # Authentic brushed museum antique champagne-brass (1-to-1 with Panel 1 pale antique brass — ZERO saturated greenish-mustard!) + radial lathe grain + dark umber patina in engraved ticks!
        _forged_metal((0.004, 0.003, 0.0015, 1.0), (0.335, 0.252, 0.122, 1.0), metallic=0.93, r_min=0.18, r_max=0.46, bump_str=0.22, vor_scale=0.20, noise_scale=0.030, dist=8.5, pat_mult=0.32, edge_wear=0.42, lathe_aniso=True, fine_pit_scale=1.15, ao_power=3.20)
    elif kind == "gold_inlay":
        # Gleaming 22k horological damascene gold filigree inlay contrasting vividly against dark heat-blued steel hands!
        _forged_metal((0.08, 0.048, 0.008, 1.0), (0.72, 0.50, 0.14, 1.0), metallic=0.97, r_min=0.12, r_max=0.22, bump_str=0.04, vor_scale=0.28, noise_scale=0.04, dist=5.5, pat_mult=0.10, edge_wear=0.35, ao_power=2.0)
    elif kind == "copper_patina":
        _forged_metal((0.05, 0.16, 0.13, 1.0), (0.68, 0.38, 0.21, 1.0), metallic=0.88, r_min=0.24, r_max=0.50, bump_str=0.22)
    elif kind == "forged_steel":
        # Authentic 15th-century Milanese DARK OIL-QUENCHED PLANISHED STEEL: crisp directional brushed luster + subtle hand-hammered facets + deep forge-soot AO inside valleys & overlaps (ZERO noisy speckled grunge!)
        _forged_metal((0.002, 0.0025, 0.0032, 1.0), (0.175, 0.184, 0.198, 1.0), metallic=0.93, r_min=0.17, r_max=0.68, bump_str=0.34, vor_scale=0.11, noise_scale=0.024, dist=10.5, pat_mult=0.44, edge_wear=0.76, fine_pit_scale=0.88, ao_power=3.55)
    elif kind == "dark_steel":
        _forged_metal((0.003, 0.0035, 0.0045, 1.0), (0.118, 0.126, 0.142, 1.0), metallic=0.91, r_min=0.22, r_max=0.58, bump_str=0.30, vor_scale=0.14, noise_scale=0.032, dist=9.0, pat_mult=0.40, edge_wear=0.48, fine_pit_scale=0.95, ao_power=2.95)
    elif kind == "blued_steel":
        # Authentic aged watchmaker dark heat-blued steel (refined deep navy-indigo sheen — ZERO jarring cartoon cobalt!)
        _forged_metal((0.003, 0.008, 0.022, 1.0), (0.032, 0.068, 0.155, 1.0), metallic=0.94, r_min=0.14, r_max=0.26, bump_str=0.04, noise_scale=0.04, dist=7.0, pat_mult=0.18, edge_wear=0.44, ao_power=2.25)
    elif kind == "ruby_jewel":
        # Deeply faceted translucent Pigeon-Blood corundum cabochon (IOR=1.77, dark garnet perimeter + luminous crimson faceted heart, ZERO flat opaque candy dot!)
        lw_r = nt.nodes.new("ShaderNodeLayerWeight")
        lw_r.inputs["Blend"].default_value = 0.48
        mix_r = nt.nodes.new("ShaderNodeMix")
        mix_r.data_type = "RGBA"
        mix_r.inputs["A"].default_value = (0.72, 0.006, 0.022, 1.0)
        mix_r.inputs["B"].default_value = (0.05, 0.0006, 0.002, 1.0)
        nt.links.new(lw_r.outputs["Facing"], mix_r.inputs["Factor"])
        nt.links.new(mix_r.outputs["Result"], bsdf.inputs["Base Color"])
        bsdf.inputs["Metallic"].default_value = 0.0
        bsdf.inputs["Roughness"].default_value = 0.006
        if "IOR" in bsdf.inputs:
            bsdf.inputs["IOR"].default_value = 1.77
        if "Transmission Weight" in bsdf.inputs:
            bsdf.inputs["Transmission Weight"].default_value = 0.96
        if "Coat Weight" in bsdf.inputs:
            bsdf.inputs["Coat Weight"].default_value = 1.0
            bsdf.inputs["Coat Roughness"].default_value = 0.004
        if "Emission Color" in bsdf.inputs:
            nt.links.new(mix_r.outputs["Result"], bsdf.inputs["Emission Color"])
            bsdf.inputs["Emission Strength"].default_value = 0.18
    elif kind == "embercore_flame":
        # Realistic delicate flickering teardrop candle flame (warm incandescent amber core grading smoothly to deep burnt-orange edges — ZERO blown-out white pill!)
        lw_fl = nt.nodes.new("ShaderNodeLayerWeight")
        lw_fl.inputs["Blend"].default_value = 0.44
        mix_fl = nt.nodes.new("ShaderNodeMix")
        mix_fl.data_type = "RGBA"
        mix_fl.inputs["A"].default_value = (1.0, 0.78, 0.28, 1.0)
        mix_fl.inputs["B"].default_value = (0.96, 0.28, 0.02, 1.0)
        nt.links.new(lw_fl.outputs["Facing"], mix_fl.inputs["Factor"])
        nt.links.new(mix_fl.outputs["Result"], bsdf.inputs["Base Color"])
        bsdf.inputs["Roughness"].default_value = 0.12
        if "Emission Color" in bsdf.inputs:
            nt.links.new(mix_fl.outputs["Result"], bsdf.inputs["Emission Color"])
            bsdf.inputs["Emission Strength"].default_value = 4.2
    elif kind == "amber_glass_dome":
        # Crystal-clear antique hand-blown fluted amber lantern glass
        out_node = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None)
        if out_node is not None:
            transp = nt.nodes.new("ShaderNodeBsdfTransparent")
            transp.inputs["Color"].default_value = (1.0, 0.86, 0.58, 1.0)
            gloss = nt.nodes.new("ShaderNodeBsdfGlossy")
            gloss.inputs["Color"].default_value = (1.0, 0.82, 0.48, 1.0)
            gloss.inputs["Roughness"].default_value = 0.06
            lw_g = nt.nodes.new("ShaderNodeLayerWeight")
            lw_g.inputs["Blend"].default_value = 0.26
            mix_sh = nt.nodes.new("ShaderNodeMixShader")
            nt.links.new(lw_g.outputs["Fresnel"], mix_sh.inputs["Fac"])
            nt.links.new(transp.outputs["BSDF"], mix_sh.inputs[1])
            nt.links.new(gloss.outputs["BSDF"], mix_sh.inputs[2])
            nt.links.new(mix_sh.outputs["Shader"], out_node.inputs["Surface"])
    elif kind == "embercore_glow":
        # TRUE THIN-WALL (`1.64mm`) CRYSTAL-CLEAR FLUTED BOROSILICATE ANTIQUE GLASS (thin-shell `IOR=1.08` avoids solid-lens magnification so the delicate inner sculpted candle flame & brass wick cup remain 100% RAZOR-CLEAR inside!)
        out_node = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None)
        if out_node is not None:
            tc_g = nt.nodes.new("ShaderNodeTexCoord")
            sep_g = nt.nodes.new("ShaderNodeSeparateXYZ")
            nt.links.new(tc_g.outputs["Generated"], sep_g.inputs["Vector"])
            smoke_c = nt.nodes.new("ShaderNodeMix")
            smoke_c.data_type = "RGBA"
            smoke_c.inputs["A"].default_value = (1.0, 0.88, 0.62, 1.0)
            smoke_c.inputs["B"].default_value = (0.62, 0.48, 0.30, 1.0)
            z_sm = nt.nodes.new("ShaderNodeMapRange")
            z_sm.clamp = True
            z_sm.inputs["From Min"].default_value = 0.55
            z_sm.inputs["From Max"].default_value = 0.98
            nt.links.new(sep_g.outputs["Z"], z_sm.inputs["Value"])
            nt.links.new(z_sm.outputs["Result"], smoke_c.inputs["Factor"])
            transp = nt.nodes.new("ShaderNodeBsdfTransparent")
            nt.links.new(smoke_c.outputs["Result"], transp.inputs["Color"])
            refract = nt.nodes.new("ShaderNodeBsdfRefraction")
            nt.links.new(smoke_c.outputs["Result"], refract.inputs["Color"])
            refract.inputs["Roughness"].default_value = 0.025
            refract.inputs["IOR"].default_value = 1.06
            mix_tr = nt.nodes.new("ShaderNodeMixShader")
            mix_tr.inputs["Fac"].default_value = 0.14
            nt.links.new(transp.outputs["BSDF"], mix_tr.inputs[1])
            nt.links.new(refract.outputs["BSDF"], mix_tr.inputs[2])
            gloss = nt.nodes.new("ShaderNodeBsdfGlossy")
            gloss.inputs["Color"].default_value = (1.0, 0.90, 0.68, 1.0)
            gloss.inputs["Roughness"].default_value = 0.03
            lw_g = nt.nodes.new("ShaderNodeLayerWeight")
            lw_g.inputs["Blend"].default_value = 0.24
            mix_sh = nt.nodes.new("ShaderNodeMixShader")
            nt.links.new(lw_g.outputs["Fresnel"], mix_sh.inputs["Fac"])
            nt.links.new(mix_tr.outputs["Shader"], mix_sh.inputs[1])
            nt.links.new(gloss.outputs["BSDF"], mix_sh.inputs[2])
            nt.links.new(mix_sh.outputs["Shader"], out_node.inputs["Surface"])
    elif kind in ("cut_cap", "cut_cap_static"):
        # True unmistakable CRIMSON-RED solid wall section cap EXCLUSIVELY for STATIC frame/housing/base/cuff (100% matches STATIC CUT=RED legend!)
        bsdf.inputs["Base Color"].default_value = (0.82, 0.14, 0.10, 1.0)
        bsdf.inputs["Metallic"].default_value = 0.0
        bsdf.inputs["Roughness"].default_value = 0.56
        if "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = (0.82, 0.14, 0.10, 1.0)
            bsdf.inputs["Emission Strength"].default_value = 0.22
    elif kind == "cut_cap_moving":
        # Vivid Cobalt-Blue solid wall section cap for MOVING door/gears/fingers/lames!
        bsdf.inputs["Base Color"].default_value = (0.14, 0.56, 0.94, 1.0)
        bsdf.inputs["Metallic"].default_value = 0.0
        bsdf.inputs["Roughness"].default_value = 0.56
        if "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = (0.14, 0.56, 0.94, 1.0)
            bsdf.inputs["Emission Strength"].default_value = 0.22
    elif kind == "cut_cap_moving_alt":
        # Distinct Deep Navy-Indigo section cap for adjacent MOVING kinematic links (e.g. Yaw Yoke vs Cobalt Pitch Drum!)
        bsdf.inputs["Base Color"].default_value = (0.07, 0.24, 0.52, 1.0)
        bsdf.inputs["Metallic"].default_value = 0.0
        bsdf.inputs["Roughness"].default_value = 0.56
        if "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = (0.07, 0.24, 0.52, 1.0)
            bsdf.inputs["Emission Strength"].default_value = 0.18
    elif kind == "cut_cap_moving_teal":
        # Distinct Cyan-Teal section cap for 3rd adjacent moving/removable assembly (e.g. Bolted Removable Rear Dome vs Cobalt Drum!)
        bsdf.inputs["Base Color"].default_value = (0.08, 0.68, 0.74, 1.0)
        bsdf.inputs["Metallic"].default_value = 0.0
        bsdf.inputs["Roughness"].default_value = 0.54
        if "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = (0.08, 0.68, 0.74, 1.0)
            bsdf.inputs["Emission Strength"].default_value = 0.20
    elif kind == "cut_cap_core":
        # Vivid Amber-Gold solid wall section cap for HOLLOW DIFFUSER / LINER / CORE!
        bsdf.inputs["Base Color"].default_value = (0.94, 0.68, 0.14, 1.0)
        bsdf.inputs["Metallic"].default_value = 0.0
        bsdf.inputs["Roughness"].default_value = 0.56
        if "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = (0.94, 0.68, 0.14, 1.0)
            bsdf.inputs["Emission Strength"].default_value = 0.20
    elif kind == "cut_cap_pin":
        # Vivid Emerald-Green solid section cap EXCLUSIVELY for PINS / FASTENERS / JEWELS (100% non-conflicting with RED=STATIC!)
        bsdf.inputs["Base Color"].default_value = (0.14, 0.88, 0.44, 1.0)
        bsdf.inputs["Metallic"].default_value = 0.0
        bsdf.inputs["Roughness"].default_value = 0.48
        if "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = (0.14, 0.88, 0.44, 1.0)
            bsdf.inputs["Emission Strength"].default_value = 0.26
    elif kind == "ivory_dial":
        _ao_mix((0.36, 0.32, 0.25, 1.0), (0.86, 0.82, 0.72, 1.0), metallic=0.0, roughness=0.36)
    elif kind == "leather_dark":
        # Authentic deep oiled espresso-charcoal calfskin arming glove leather: fine soft skin creases & subtle satin sheen (ZERO coarse cork/sandpaper speckles!)
        ao_l = nt.nodes.new("ShaderNodeAmbientOcclusion")
        ao_l.samples = 10
        ao_l.inputs["Distance"].default_value = 8.0
        tc_l = nt.nodes.new("ShaderNodeTexCoord")
        n_fold = nt.nodes.new("ShaderNodeTexNoise")
        n_fold.inputs["Scale"].default_value = 0.09
        n_fold.inputs["Detail"].default_value = 5.0
        n_fold.inputs["Roughness"].default_value = 0.58
        nt.links.new(tc_l.outputs["Object"], n_fold.inputs["Vector"])
        n_grain = nt.nodes.new("ShaderNodeTexNoise")
        n_grain.inputs["Scale"].default_value = 1.45
        n_grain.inputs["Detail"].default_value = 6.0
        n_grain.inputs["Roughness"].default_value = 0.65
        nt.links.new(tc_l.outputs["Object"], n_grain.inputs["Vector"])
        mix_lc = nt.nodes.new("ShaderNodeMix")
        mix_lc.data_type = "RGBA"
        mix_lc.inputs["A"].default_value = (0.014, 0.011, 0.009, 1.0)
        mix_lc.inputs["B"].default_value = (0.048, 0.036, 0.026, 1.0)
        nt.links.new(ao_l.outputs["AO"], mix_lc.inputs["Factor"])
        nt.links.new(mix_lc.outputs["Result"], bsdf.inputs["Base Color"])
        bsdf.inputs["Metallic"].default_value = 0.0
        bsdf.inputs["Roughness"].default_value = 0.72
        if "Specular IOR Level" in bsdf.inputs:
            bsdf.inputs["Specular IOR Level"].default_value = 0.22
        mix_lb = nt.nodes.new("ShaderNodeMath")
        mix_lb.operation = "MULTIPLY_ADD"
        mix_lb.inputs[1].default_value = 0.65
        nt.links.new(n_fold.outputs["Fac"], mix_lb.inputs[0])
        g_w = nt.nodes.new("ShaderNodeMath")
        g_w.operation = "MULTIPLY"
        g_w.inputs[1].default_value = 0.35
        nt.links.new(n_grain.outputs["Fac"], g_w.inputs[0])
        nt.links.new(g_w.outputs["Value"], mix_lb.inputs[2])
        bmp_l = nt.nodes.new("ShaderNodeBump")
        bmp_l.inputs["Strength"].default_value = 0.34
        bmp_l.inputs["Distance"].default_value = 0.26
        nt.links.new(mix_lb.outputs["Value"], bmp_l.inputs["Height"])
        nt.links.new(bmp_l.outputs["Normal"], bsdf.inputs["Normal"])
    elif kind == "cutaway_accent":
        # Crisp unmistakable steel-blue for MOVING articulated sub-assemblies (strictly matches unified Panel 4 legend!)
        _ao_mix((0.12, 0.28, 0.48, 1.0), (0.36, 0.62, 0.88, 1.0), metallic=0.0, roughness=0.48)
    elif kind == "cutaway_accent_alt":
        # Deep indigo variant for alternating adjacent MOVING sub-assemblies (stays 100% in MOVING blue family!)
        _ao_mix((0.07, 0.18, 0.34, 1.0), (0.18, 0.38, 0.62, 1.0), metallic=0.0, roughness=0.48)
    elif kind == "cutaway_accent_teal":
        # Crisp cyan-teal variant for bolted removable housings/domes
        _ao_mix((0.06, 0.32, 0.36, 1.0), (0.18, 0.66, 0.72, 1.0), metallic=0.0, roughness=0.48)
    elif kind == "cutaway_brass":
        # Warm antique gold-amber for DIFFUSER / LINER / CORE sub-assemblies
        _ao_mix((0.36, 0.22, 0.06, 1.0), (0.88, 0.68, 0.26, 1.0), metallic=0.0, roughness=0.44)
    elif kind == "cutaway_pin":
        # Vivid EMERALD-GREEN exclusively for PIN / FASTENER / JEWEL (ZERO color collision with Terracotta-Red STATIC cut caps!)
        bsdf.inputs["Base Color"].default_value = (0.14, 0.88, 0.44, 1.0)
        bsdf.inputs["Metallic"].default_value = 0.0
        bsdf.inputs["Roughness"].default_value = 0.38
        if "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = (0.14, 0.88, 0.44, 1.0)
            bsdf.inputs["Emission Strength"].default_value = 0.22
    else:
        # Honest matte warm-grey Weta sculptor clay with crisp tight crevice AO so every 0.5 mm flute, rivet, bevel & V-tick pops!
        ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
        ao.samples = 14
        ao.inputs["Distance"].default_value = 4.6
        ao_pow = nt.nodes.new("ShaderNodeMath")
        ao_pow.operation = "POWER"
        ao_pow.inputs[1].default_value = 2.05
        nt.links.new(ao.outputs["AO"], ao_pow.inputs[0])
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.inputs["A"].default_value = (0.075, 0.080, 0.090, 1.0)
        mix.inputs["B"].default_value = (0.64, 0.625, 0.60, 1.0)
        nt.links.new(ao_pow.outputs["Value"], mix.inputs["Factor"])
        nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
        bsdf.inputs["Metallic"].default_value = 0.0
        bsdf.inputs["Roughness"].default_value = 0.50
        bev = nt.nodes.new("ShaderNodeBevel")
        bev.samples = 4
        bev.inputs["Radius"].default_value = 0.12
        nt.links.new(bev.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def _blender_apply_edge_split(obj, split_deg: float = 34.0) -> None:
    import math

    for p in obj.data.polygons:
        p.use_smooth = True
    mod = obj.modifiers.new(name="CrispEdgeSplit", type="EDGE_SPLIT")
    mod.use_edge_angle = True
    mod.split_angle = math.radians(split_deg)
    mod.use_edge_sharp = False


def _blender_render_panel(job: Dict[str, Any]) -> None:
    import math
    import bpy  # type: ignore
    import mathutils  # type: ignore

    manifest_path = Path(str(job["manifest"]))
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    out_png = Path(str(job["out_png"]))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    width = int(job.get("width", 720))
    height = int(job.get("height", 720))
    samples = min(44, int(job.get("samples", 36)))
    az_deg = float(job.get("az_deg", -28.0))
    el_deg = float(job.get("el_deg", 16.0))
    mode = str(job.get("mode", "hero"))  # "hero" | "clay" | "cutaway_clay" | "exploded_clay"
    dist_margin = float(job.get("margin", 1.18))
    focus_box = job.get("focus_box")  # optional [xmin, ymin, zmin, xmax, ymax, zmax]
    lens_mm = float(job.get("lens", 72.0))
    show_plinth = bool(job.get("show_plinth", False))
    add_ember_light = bool(job.get("ember_light", False))
    ember_pos = job.get("ember_pos", [0.0, 0.0, 90.0])
    # Optional half-space cutaway slice plane! {"normal": [nx, ny, nz], "origin": [ox, oy, oz]}
    cut_plane = job.get("cut_plane")
    color_by_part = bool(job.get("color_by_part", False))

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    # Preserve 100% of razor-crisp hammered metal facets, cast grain & engraved ticks via OIDN Albedo+Normal AOV passes!
    try:
        scene.cycles.denoiser = "OPENIMAGEDENOISE"
        scene.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    except Exception:
        pass
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        for dev_type in ("OPTIX", "CUDA"):
            try:
                prefs.compute_device_type = dev_type
                prefs.get_devices()
                if any(d.type == dev_type for d in prefs.devices):
                    for d in prefs.devices:
                        d.use = d.type == dev_type
                    scene.cycles.device = "GPU"
                    break
            except Exception:
                continue
    except Exception:
        scene.cycles.device = "CPU"

    # Import all sub-bodies
    loaded_objs = []
    mat_cache: Dict[str, Any] = {}

    def _get_mat(mkind: str):
        if mkind not in mat_cache:
            mat_cache[mkind] = _blender_make_material(bpy, mkind)
        return mat_cache[mkind]

    clay_palette_cycle = ["clay", "cutaway_accent", "cutaway_brass", "cutaway_pin"]

    for idx, entry in enumerate(manifest["parts"]):
        if mode == "hero" and entry.get("hero_skip", False):
            continue
        if mode == "clay" and entry.get("clay_skip", False):
            continue
        if mode == "exploded_clay" and entry.get("exploded_skip", False):
            continue
        sp = Path(entry["stl"])
        if not sp.is_file():
            continue
        before = set(scene.objects)
        if hasattr(bpy.ops.wm, "stl_import"):
            bpy.ops.wm.stl_import(filepath=str(sp))
        else:
            bpy.ops.import_mesh.stl(filepath=str(sp))
        new_objs = [o for o in scene.objects if o not in before and o.type == "MESH"]
        if not new_objs:
            continue
        obj = new_objs[0]
        obj.name = entry["name"]
        # Keep razor-crisp diamond-cut flat facets on crystal cores (`EmberCore_Diffuser`) while smoothly beveling forged metalwork!
        _blender_apply_edge_split(obj, split_deg=12.0 if "Diffuser" in obj.name else 22.0)

        if mode == "hero":
            mk = str(entry.get("material", "aged_bronze"))
        elif mode in ("clay",):
            mk = "clay"
        elif mode in ("cutaway_clay", "exploded_clay"):
            mat_name = str(entry.get("material", ""))
            if mat_name.startswith("cut_cap"):
                mk = mat_name
            elif color_by_part:
                # STRICT TRUTHFUL LEGEND MAPPING (100% matches Panel 4A legend bar!)
                role = str(entry.get("role", "moving"))
                if role == "static":
                    mk = "clay"
                elif role == "moving":
                    mk = "cutaway_accent"
                elif role == "moving_alt":
                    mk = "cutaway_accent_alt"
                elif role == "moving_teal":
                    mk = "cutaway_accent_teal"
                elif role in ("diffuser", "core", "brass"):
                    mk = "cutaway_brass"
                elif role in ("pin", "jewel", "fastener"):
                    mk = "cutaway_pin"
                elif role.startswith("cut_cap"):
                    mk = role
                else:
                    mk = "cutaway_accent"
            else:
                mk = "clay"
        else:
            mk = "clay"

        obj.data.materials.clear()
        obj.data.materials.append(_get_mat(mk))
        loaded_objs.append(obj)

    if not loaded_objs:
        raise RuntimeError(f"No STL meshes imported from manifest {manifest_path}")

    # Optional visual cutaway plane via Boolean box with CONTRASTING CUT-CAP MATERIAL & optional hidden background parts!
    if cut_plane is not None:
        cp_n = mathutils.Vector(cut_plane["normal"]).normalized()
        cp_o = mathutils.Vector(cut_plane["origin"])
        cut_targets = set(cut_plane.get("parts", []))
        hide_names = set(cut_plane.get("hide_parts", []))
        hide_prefixes = tuple(cut_plane.get("hide_prefixes", []))
        cap_mat = _get_mat("cut_cap")
        # Giant half-space box centered along +cp_n carrying contrasting cut-cap material (auto-transferred onto sliced faces!)
        bpy.ops.mesh.primitive_cube_add(size=1200.0)
        cutter = bpy.context.active_object
        cutter.name = "_CutawayPlaneBox"
        cutter.data.materials.clear()
        cutter.data.materials.append(cap_mat)
        rot_q = mathutils.Vector((0.0, 0.0, 1.0)).rotation_difference(cp_n)
        cutter.rotation_mode = "QUATERNION"
        cutter.rotation_quaternion = rot_q
        cutter.location = cp_o + cp_n * 600.0
        cutter.hide_render = True
        cutter.hide_viewport = True
        for obj in loaded_objs:
            if (obj.name in hide_names) or (hide_prefixes and any(obj.name.startswith(p) for p in hide_prefixes)):
                obj.hide_render = True
                obj.hide_viewport = True
                continue
            if (not cut_targets) or (obj.name in cut_targets):
                obj.data.materials.append(cap_mat)
                bm = obj.modifiers.new(name="CutawayBool", type="BOOLEAN")
                bm.operation = "DIFFERENCE"
                bm.solver = "EXACT"
                bm.object = cutter

    bpy.context.view_layer.update()

    # Compute overall bounds
    xs, ys, zs = [], [], []
    for obj in loaded_objs:
        for c in obj.bound_box:
            wc = obj.matrix_world @ mathutils.Vector(c)
            xs.append(wc.x)
            ys.append(wc.y)
            zs.append(wc.z)
    if focus_box is not None:
        xmin, ymin, zmin, xmax, ymax, zmax = [float(v) for v in focus_box]
    else:
        xmin, xmax = min(xs), max(xs)
        ymin, ymax = min(ys), max(ys)
        zmin, zmax = min(zs), max(zs)

    cx, cy, cz = 0.5 * (xmin + xmax), 0.5 * (ymin + ymax), 0.5 * (zmin + zmax)
    dx, dy, dz = max(xmax - xmin, 5.0), max(ymax - ymin, 5.0), max(zmax - zmin, 5.0)
    span = max(dx, dy, dz)

    # Shift everything so object center XY = (0,0) and Zmin = 0 if not focus_box? No, keep coords exact & aim cam at (cx,cy,cz)!
    target_pt = mathutils.Vector((cx, cy, cz))

    if show_plinth and mode == "hero":
        # Seamless radial-fading obsidian shadow-catcher floor (soft contact shadows & warm amber spill, ZERO horizon line!)
        full_zmin = min(zs)
        floor_sz = span * 5.2
        bpy.ops.mesh.primitive_plane_add(size=floor_sz, location=(cx, cy, full_zmin - 0.15))
        plinth = bpy.context.active_object
        p_mat = bpy.data.materials.new("MuseumSeamlessFloor")
        p_mat.use_nodes = True
        pnt = p_mat.node_tree
        pb = pnt.nodes.get("Principled BSDF")
        pout = next((n for n in pnt.nodes if n.type == "OUTPUT_MATERIAL"), None)
        if pb and pout:
            # Fine honed dark museum slate tabletop (fine micro-grain & tight contact AO — ZERO blotchy specular smear!)
            pb.inputs["Base Color"].default_value = (0.018, 0.020, 0.024, 1.0)
            pb.inputs["Metallic"].default_value = 0.0
            if "Specular IOR Level" in pb.inputs:
                pb.inputs["Specular IOR Level"].default_value = 0.16
            tc = pnt.nodes.new("ShaderNodeTexCoord")
            fn_fl = pnt.nodes.new("ShaderNodeTexNoise")
            fn_fl.inputs["Scale"].default_value = 0.62
            fn_fl.inputs["Detail"].default_value = 8.0
            fn_fl.inputs["Roughness"].default_value = 0.68
            pnt.links.new(tc.outputs["Object"], fn_fl.inputs["Vector"])
            fr_mr = pnt.nodes.new("ShaderNodeMapRange")
            fr_mr.clamp = True
            fr_mr.inputs["From Min"].default_value = 0.25
            fr_mr.inputs["From Max"].default_value = 0.75
            fr_mr.inputs["To Min"].default_value = 0.56
            fr_mr.inputs["To Max"].default_value = 0.78
            pnt.links.new(fn_fl.outputs["Fac"], fr_mr.inputs["Value"])
            pnt.links.new(fr_mr.outputs["Result"], pb.inputs["Roughness"])
            fbmp = pnt.nodes.new("ShaderNodeBump")
            fbmp.inputs["Strength"].default_value = 0.08
            fbmp.inputs["Distance"].default_value = 0.16
            pnt.links.new(fn_fl.outputs["Fac"], fbmp.inputs["Height"])
            pnt.links.new(fbmp.outputs["Normal"], pb.inputs["Normal"])

            vlen = pnt.nodes.new("ShaderNodeVectorMath")
            vlen.operation = "LENGTH"
            pnt.links.new(tc.outputs["Object"], vlen.inputs[0])
            mr_f = pnt.nodes.new("ShaderNodeMapRange")
            mr_f.clamp = True
            mr_f.inputs["From Min"].default_value = span * 0.48
            mr_f.inputs["From Max"].default_value = span * 2.15
            mr_f.inputs["To Min"].default_value = 1.0
            mr_f.inputs["To Max"].default_value = 0.0
            pnt.links.new(vlen.outputs["Value"], mr_f.inputs["Value"])
            tr = pnt.nodes.new("ShaderNodeBsdfTransparent")
            ms = pnt.nodes.new("ShaderNodeMixShader")
            pnt.links.new(mr_f.outputs["Result"], ms.inputs["Fac"])
            pnt.links.new(tr.outputs["BSDF"], ms.inputs[1])
            pnt.links.new(pb.outputs["BSDF"], ms.inputs[2])
            pnt.links.new(ms.outputs["Shader"], pout.inputs["Surface"])
        plinth.data.materials.append(p_mat)

    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    scene.view_settings.exposure = 0.28 if mode == "hero" else (0.14 if mode in ("exploded_clay", "cutaway_clay") else 0.08)

    # World backdrop — HIGH-CONTRAST WETA DARK-ROOM STUDIO (`5:1` key:fill discipline!):
    # Camera rays see a refined dark museum slate gradient (NEVER clipped `#000000` void!).
    # Glossy reflection rays see a DARK negative-fill studio dome (`0.04` base) punctuated ONLY by narrow crisp softbox
    # highlight ribbons (`0.88` peak) so dark forged steel, antique bronze, and horological brass gleam sharply WITHOUT
    # ever washing out crevices into pale pewter/gray primer!
    world = bpy.data.worlds.new("MechStudioWorld")
    scene.world = world
    world.use_nodes = True
    wnt = world.node_tree
    bg = wnt.nodes.get("Background")
    wout = next((n for n in wnt.nodes if n.type == "OUTPUT_WORLD"), None)
    if mode == "hero" and wout is not None:
        # Subtle dark-slate studio vignette for camera background (`#0E1218 -> #1A2029`)
        wtc = wnt.nodes.new("ShaderNodeTexCoord")
        wsep = wnt.nodes.new("ShaderNodeSeparateXYZ")
        wnt.links.new(wtc.outputs["Generated"], wsep.inputs["Vector"])
        cam_grad = wnt.nodes.new("ShaderNodeMix")
        cam_grad.data_type = "RGBA"
        cam_grad.inputs["A"].default_value = (0.011, 0.014, 0.019, 1.0)
        cam_grad.inputs["B"].default_value = (0.022, 0.027, 0.035, 1.0)
        cam_z = wnt.nodes.new("ShaderNodeMapRange")
        cam_z.clamp = True
        cam_z.inputs["From Min"].default_value = 0.15
        cam_z.inputs["From Max"].default_value = 0.85
        wnt.links.new(wsep.outputs["Z"], cam_z.inputs["Value"])
        wnt.links.new(cam_z.outputs["Result"], cam_grad.inputs["Factor"])
        wnt.links.new(cam_grad.outputs["Result"], bg.inputs["Color"])
        bg.inputs["Strength"].default_value = 0.72
        # High-contrast negative-fill glossy studio dome (90% dark negative fill + sharp narrow specular softbox ribbons!)
        wwave = wnt.nodes.new("ShaderNodeTexWave")
        wwave.wave_type = "BANDS"
        wwave.bands_direction = "DIAGONAL"
        wwave.inputs["Scale"].default_value = 1.9
        wwave.inputs["Distortion"].default_value = 0.65
        wwave.inputs["Detail"].default_value = 1.5
        wnt.links.new(wtc.outputs["Generated"], wwave.inputs["Vector"])
        wramp = wnt.nodes.new("ShaderNodeMapRange")
        wramp.clamp = True
        wramp.inputs["From Min"].default_value = 0.78
        wramp.inputs["From Max"].default_value = 0.96
        wramp.inputs["To Min"].default_value = 0.04
        wramp.inputs["To Max"].default_value = 0.88
        wnt.links.new(wwave.outputs["Fac"], wramp.inputs["Value"])
        wcol = wnt.nodes.new("ShaderNodeMix")
        wcol.data_type = "RGBA"
        wcol.inputs["A"].default_value = (0.18, 0.22, 0.28, 1.0)
        wcol.inputs["B"].default_value = (1.0, 0.94, 0.84, 1.0)
        wnt.links.new(wsep.outputs["Z"], wcol.inputs["Factor"])
        bg_env = wnt.nodes.new("ShaderNodeBackground")
        wnt.links.new(wcol.outputs["Result"], bg_env.inputs["Color"])
        wnt.links.new(wramp.outputs["Result"], bg_env.inputs["Strength"])
        lp = wnt.nodes.new("ShaderNodeLightPath")
        wmix = wnt.nodes.new("ShaderNodeMixShader")
        wnt.links.new(lp.outputs["Is Camera Ray"], wmix.inputs["Fac"])
        wnt.links.new(bg_env.outputs["Background"], wmix.inputs[1])
        wnt.links.new(bg.outputs["Background"], wmix.inputs[2])
        wnt.links.new(wmix.outputs["Shader"], wout.inputs["Surface"])
    elif mode == "hero":
        bg.inputs["Color"].default_value = (0.013, 0.016, 0.020, 1.0)
        bg.inputs["Strength"].default_value = 0.42
    elif mode in ("exploded_clay", "cutaway_clay"):
        # Transparent RGBA film so confirmation plate composer achieves 100% pixel-perfect tight auto-crop (ZERO wasted dead margin!)
        scene.render.film_transparent = True
        scene.render.image_settings.color_mode = "RGBA"
        bg.inputs["Color"].default_value = (0.12, 0.14, 0.18, 1.0)
        bg.inputs["Strength"].default_value = 0.72
    else:
        # Deep studio charcoal-slate backdrop behind bright warm-grey clay so every bail, flute & silhouette edge pops with ZERO washout!
        bg.inputs["Color"].default_value = (0.22, 0.24, 0.28, 1.0)
        bg.inputs["Strength"].default_value = 0.44

    def _add_area(name: str, loc, energy: float, sx: float, sy: float, color=(1.0, 1.0, 1.0)):
        ld = bpy.data.lights.new(name=name, type="AREA")
        ld.shape = "RECTANGLE"
        ld.energy = energy
        ld.size = sx
        ld.size_y = sy
        ld.color = color
        lo = bpy.data.objects.new(name=name, object_data=ld)
        scene.collection.objects.link(lo)
        lo.location = loc
        lo.rotation_euler = (target_pt - mathutils.Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        return ld

    d = span * 2.0
    base_e = d * d * 4.2
    prop_tag = str(job.get("prop_id", ""))
    if mode == "hero":
        # TRUE 5:1 WETA WORKSHOP MUSEUM STUDIO LIGHTING (dramatic directional key + crisp silhouette rims + controlled fill — ZERO flat wrap wash!)
        if prop_tag == "M1_Lantern":
            # Balanced +1.6-stop warm-cool Weta museum studio rig (reveals 100% of Gothic dormers, spires, tracery & oil-rubbed cast-iron patina while preserving dramatic interior amber lantern bounce & crisp cast shadows!)
            _add_area("KeyWarm", (cx - d * 0.94, cy - d * 0.86, cz + d * 0.68), base_e * 3.85, span * 0.88, span * 1.15, (1.0, 0.95, 0.87))
            _add_area("FrontSoftLift", (cx - d * 0.08, cy - d * 1.24, cz + d * 0.32), base_e * 1.45, span * 1.18, span * 1.24, (1.0, 0.96, 0.90))
            _add_area("FillCool", (cx + d * 1.12, cy - d * 0.74, cz + d * 0.38), base_e * 1.65, span * 1.18, span * 1.25, (0.88, 0.93, 1.0))
            _add_area("TopLeftSpireRim", (cx - d * 0.72, cy + d * 0.92, cz + d * 0.94), base_e * 3.25, span * 0.74, span * 1.12, (0.90, 0.95, 1.0))
            _add_area("RightRim", (cx + d * 0.74, cy + d * 1.02, cz + d * 0.54), base_e * 2.85, span * 0.78, span * 1.20, (1.0, 0.93, 0.84))
            _add_area("HingeKicker", (cx - d * 1.12, cy - d * 0.64, cz + d * 0.14), base_e * 1.75, span * 0.64, span * 1.12, (0.95, 0.96, 1.0))
        elif prop_tag == "M2_Astrolabe":
            # Crisp horological key + warm cavity lift revealing deep gear train & blued hands + tabletop grounding + cool/warm silhouette rims!
            _add_area("KeyWarm", (cx - d * 0.86, cy - d * 0.92, cz + d * 0.66), base_e * 3.25, span * 0.78, span * 0.98, (1.0, 0.96, 0.88))
            _add_area("FillCool", (cx + d * 1.10, cy - d * 0.80, cz + d * 0.36), base_e * 1.45, span * 1.15, span * 1.20, (0.90, 0.94, 1.0))
            _add_area("DialCavityLift", (cx - d * 0.08, cy - d * 1.22, cz + d * 0.30), base_e * 2.45, span * 0.98, span * 0.98, (1.0, 0.94, 0.82))
            _add_area("DialRightKicker", (cx + d * 0.86, cy - d * 0.94, cz + d * 0.56), base_e * 1.75, span * 0.60, span * 0.70, (1.0, 0.96, 0.88))
            _add_area("BackLeftRim", (cx - d * 1.06, cy + d * 0.76, cz + d * 0.54), base_e * 2.95, span * 0.62, span * 1.08, (0.92, 0.95, 1.0))
            _add_area("BackRightRim", (cx + d * 1.12, cy + d * 0.72, cz + d * 0.48), base_e * 2.75, span * 0.62, span * 1.08, (1.0, 0.94, 0.84))
        elif prop_tag == "M3_Gauntlet":
            # Authentic 4.5:1 Weta armory raking key + controlled warm-cool lower-right bounce separating thumb underside & lame bevel steps cleanly!
            _add_area("ArmorRakingKey", (cx - d * 0.78, cy + d * 0.56, cz + d * 0.96), base_e * 3.85, span * 0.54, span * 0.94, (1.0, 0.96, 0.90))
            _add_area("ArmorCoolFill", (cx + d * 1.08, cy + d * 0.88, cz + d * 0.22), base_e * 1.05, span * 1.18, span * 1.18, (0.86, 0.92, 1.0))
            _add_area("ArmorCuffRim", (cx + d * 0.66, cy - d * 1.08, cz + d * 0.62), base_e * 2.85, span * 0.64, span * 1.08, (0.88, 0.94, 1.0))
            _add_area("ArmorUnderBounce", (cx - d * 0.45, cy + d * 0.92, cz - d * 0.46), base_e * 1.35, span * 1.15, span * 1.05, (0.94, 0.92, 0.88))
        else:
            _add_area("KeyWarm", (cx - d * 0.94, cy - d * 0.88, cz + d * 0.62), base_e * 2.65, span * 0.92, span * 1.18, (1.0, 0.96, 0.89))
            _add_area("FillCool", (cx + d * 1.10, cy - d * 0.78, cz + d * 0.38), base_e * 1.10, span * 1.15, span * 1.20, (0.90, 0.94, 1.0))
            _add_area("RimEdge", (cx + d * 0.56, cy + d * 1.10, cz + d * 0.60), base_e * 2.45, span * 0.82, span * 1.24, (1.0, 0.92, 0.80))
        if add_ember_light:
            # RAZOR-CRISP PHYSICAL LANTERN CANDLELIGHT: tiny point source (`0.0045*span`) casts sharp slatted Gothic cage & lancet shadows across the slate floor & plinth + warm vault bounce!
            pl = bpy.data.lights.new(name="EmberCoreGlow", type="POINT")
            pl.energy = span * span * 9.20
            pl.shadow_soft_size = span * 0.0045
            pl.color = (1.0, 0.52, 0.08)
            po = bpy.data.objects.new(name="EmberCoreGlow", object_data=pl)
            scene.collection.objects.link(po)
            po.location = mathutils.Vector(ember_pos)
            # Soft warm upper-chamber bounce illuminating the Gothic vaulted ceiling ribs & interior right-window tracery
            pl_vault = bpy.data.lights.new(name="EmberVaultBounce", type="POINT")
            pl_vault.energy = span * span * 1.45
            pl_vault.shadow_soft_size = span * 0.045
            pl_vault.color = (1.0, 0.48, 0.08)
            pvo = bpy.data.objects.new(name="EmberVaultBounce", object_data=pl_vault)
            scene.collection.objects.link(pvo)
            pvo.location = mathutils.Vector((cx, cy, ember_pos[2] + span * 0.14))
    else:
        # Crisp Weta Super-Sculpey studio raking clay lighting (strong key + crisp silhouette rim separating top bail/spires cleanly from dark-slate backdrop!)
        _add_area("ClayKey", (cx - d * 0.96, cy - d * 0.88, cz + d * 0.62), base_e * 2.85, span * 0.78, span * 1.02, (1.0, 0.98, 0.94))
        _add_area("ClayFill", (cx + d * 1.18, cy - d * 0.52, cz + d * 0.18), base_e * 0.42, span * 1.35, span * 1.25, (0.86, 0.92, 1.0))
        _add_area("ClayRim", (cx + d * 0.48, cy + d * 1.05, cz + d * 0.68), base_e * 2.15, span * 0.78, span * 1.10, (1.0, 0.98, 0.95))

    # Auto-framing camera fitting projected box height & width cleanly (supports true ORTHO cutaway sections!)
    cam_data = bpy.data.cameras.new("MechCam")
    cam_data.lens = lens_mm
    cam_data.sensor_width = 36.0
    cam_data.sensor_height = 24.0
    cam_data.sensor_fit = "VERTICAL"
    cam_data.clip_start = max(0.1, span * 0.002)
    cam_data.clip_end = max(12000.0, span * 30.0)
    cam_obj = bpy.data.objects.new("MechCam", cam_data)
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj

    az_r, el_r = math.radians(az_deg), math.radians(el_deg)
    # Approximate projected width & height from azimuth/elevation
    w_proj = abs(dx * math.cos(az_r)) + abs(dy * math.sin(az_r))
    d_proj = abs(dx * math.sin(az_r)) + abs(dy * math.cos(az_r))
    h_proj = dz * math.cos(el_r) + d_proj * abs(math.sin(el_r)) * 0.72
    aspect = float(width) / max(1.0, float(height))
    if bool(job.get("ortho", False)):
        cam_data.type = "ORTHO"
        cam_data.sensor_fit = "AUTO"
        cam_data.ortho_scale = max(w_proj, h_proj * aspect) * dist_margin if aspect >= 1.0 else max(h_proj, w_proj / max(aspect, 0.1)) * dist_margin
        dist = span * 3.2
    else:
        tan_v = (cam_data.sensor_height * 0.5) / cam_data.lens
        tan_h = tan_v * aspect
        dist = max((0.5 * h_proj * dist_margin) / tan_v, (0.5 * w_proj * dist_margin) / tan_h) + 0.52 * d_proj

    cam_obj.location = (
        cx + dist * math.cos(el_r) * math.sin(az_r),
        cy - dist * math.cos(el_r) * math.cos(az_r),
        cz + dist * math.sin(el_r),
    )
    cam_obj.rotation_euler = (target_pt - cam_obj.location).to_track_quat("-Z", "Y").to_euler()
    if mode == "cutaway_clay":
        # Crisp axial inspection fill along the section camera axis so sliced terracotta walls & internal clearances pop!
        _add_area("CutawayFront", tuple(cam_obj.location), base_e * 1.45, span * 1.1, span * 1.1, (1.0, 0.99, 0.97))

    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = str(out_png)
    bpy.ops.render.render(write_still=True)


# ==============================================================================
# HOST-SIDE GPU-LOCKED BATCH DISPATCHER + SHEET COMPOSITOR
# ==============================================================================
def render_manifest_batch(jobs: Sequence[Dict[str, Any]], timeout_s: float = 900.0) -> List[Path]:
    """Run all `jobs` in ONE GPU-locked headless Blender 5.2 OPTIX process."""
    if not jobs:
        return []
    payload_file = Path(tempfile.gettempdir()) / f"cd3d_mech_jobs_{os.getpid()}_{int(time.time()*1000)}.json"
    payload_file.write_text(json.dumps({"jobs": list(jobs)}, indent=2), encoding="utf-8")
    blender_exe = _get_blender_exe()
    cmd = [
        blender_exe,
        "--background",
        "--factory-startup",
        "--python",
        str(Path(__file__).resolve()),
        "--",
        str(payload_file),
    ]
    try:
        with blender_gpu_lock(timeout_s=timeout_s):
            res = subprocess.run(cmd, capture_output=True, text=True)
        if res.returncode != 0:
            raise RuntimeError(f"Blender mech render failed (exit {res.returncode}):\n{res.stderr[-2000:]}\n{res.stdout[-800:]}")
        missing = [j["out_png"] for j in jobs if not Path(str(j["out_png"])).is_file()]
        if missing:
            raise RuntimeError(
                f"Blender exited 0 but {len(missing)} outputs missing (first: {missing[0]}).\n"
                f"STDOUT:\n{res.stdout[-1500:]}\nSTDERR:\n{res.stderr[-1500:]}"
            )
    finally:
        payload_file.unlink(missing_ok=True)
    return [Path(str(j["out_png"])) for j in jobs]


def _load_font(size: int = 16):
    from PIL import ImageFont

    for fp in ("C:/Windows/Fonts/consolab.ttf", "C:/Windows/Fonts/segoeuib.ttf", "C:/Windows/Fonts/arialbd.ttf"):
        if Path(fp).is_file():
            try:
                return ImageFont.truetype(fp, size)
            except Exception:
                pass
    return ImageFont.load_default()


def compose_4panel_sheet(
    panel_paths: Sequence[Path],
    labels: Sequence[str],
    out_path: Path,
    title: str = "",
    panel_w: int = 640,
    panel_h: int = 640,
) -> Path:
    from PIL import Image, ImageDraw

    hdr_h = 42 if title else 0
    cap_h = 30
    n = len(panel_paths)
    sheet = Image.new("RGB", (panel_w * n, panel_h + hdr_h + cap_h), (14, 17, 23))
    draw = ImageDraw.Draw(sheet)
    f_t = _load_font(20)
    f_l = _load_font(15)
    if title:
        draw.text((16, 10), title, fill=(246, 222, 150), font=f_t)
    for i, (pp, lbl) in enumerate(zip(panel_paths, labels)):
        im = Image.open(pp).convert("RGB")
        sc = min(panel_w / im.width, panel_h / im.height)
        nw, nh = max(1, int(im.width * sc)), max(1, int(im.height * sc))
        r = im.resize((nw, nh), Image.Resampling.LANCZOS)
        tile = Image.new("RGB", (panel_w, panel_h), (18, 22, 30))
        tile.paste(r, ((panel_w - nw) // 2, (panel_h - nh) // 2))
        x0 = i * panel_w
        sheet.paste(tile, (x0, hdr_h + cap_h))
        draw.text((x0 + 12, hdr_h + 6), lbl, fill=(225, 234, 246), font=f_l)
        if i > 0:
            draw.line([(x0, hdr_h), (x0, hdr_h + cap_h + panel_h)], fill=(56, 66, 84), width=2)
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_path, quality=92)
    return out_path


def compose_confirmation_plate(
    concept_img: Path,
    hero_img: Path,
    clay_img: Path,
    cutaway_img: Path,
    out_path: Path,
    title: str = "WETA WORKSHOP MUSEUM & KINEMATIC VERIFICATION PLATE",
    sub_note: str = "",
    inset_cutaway_img: Optional[Path] = None,
    detail_cutaway_img: Optional[Path] = None,
    detail_cutaway_img_2: Optional[Path] = None,
    detail_cutaway_img_3: Optional[Path] = None,
    detail_caption: str = "C. 3.5x JOINT MACRO CUTAWAY",
    detail_caption_2: str = "D. SECONDARY JOINT MACRO",
    detail_caption_3: str = "E. TERTIARY MACRO",
    spec_badge_4b: str = "",
    spec_badge_4c: str = "",
    spec_badge_4d: str = "",
    spec_badge_4e: str = "",
    callouts_4a: Optional[Sequence[Tuple[float, float, float, float, str]]] = None,
    axes_4a: Optional[Sequence[Tuple[float, float, float, float]]] = None,
    callouts_4b: Optional[Sequence[Tuple[float, float, float, float, str]]] = None,
    callouts_4c: Optional[Sequence[Tuple[float, float, float, float, str]]] = None,
    callouts_4d: Optional[Sequence[Tuple[float, float, float, float, str]]] = None,
    callouts_4e: Optional[Sequence[Tuple[float, float, float, float, str]]] = None,
    print_dir_4c: bool = False,
    legend_pin_label: str = "PIN/JEWEL",
) -> Path:
    """
    Build an un-anchored apples-to-apples standalone confirmation plate:
    `[TARGET CONCEPT] | [MULTI-MATERIAL HERO] | [HONEST MATTE CLAY] | [EXPLODED + MULTI-PLANE ORTHOGONAL CUTAWAYS]`
    Uses exact RGBA alpha-channel tight-cropping on Panel 4A/4B/4C/4D so engineering views fill ~90% of their panes!
    """
    from PIL import Image, ImageDraw
    import numpy as _np

    def _rgba_tight_crop_on_slate(img_path: Path, slate_rgb=(34, 41, 52), pad_frac: float = 0.045):
        raw = Image.open(img_path).convert("RGBA")
        arr = _np.asarray(raw)
        alpha = arr[:, :, 3]
        if int(alpha.min()) < 200:
            ys, xs = _np.where(alpha > 16)
        else:
            rgb = arr[:, :, :3].astype(_np.int16)
            bg = _np.median(_np.vstack([rgb[0, :, :], rgb[-1, :, :], rgb[:, 0, :], rgb[:, -1, :]]), axis=0)
            ys, xs = _np.where(_np.max(_np.abs(rgb - bg[None, None, :]), axis=2) > 12)
        if len(xs) >= 40 and len(ys) >= 40:
            x0, x1 = int(xs.min()), int(xs.max())
            y0, y1 = int(ys.min()), int(ys.max())
            px_m = max(6, int((x1 - x0) * pad_frac))
            py_m = max(6, int((y1 - y0) * pad_frac))
            raw = raw.crop((max(0, x0 - px_m), max(0, y0 - py_m), min(raw.width, x1 + px_m), min(raw.height, y1 + py_m)))
        bg_im = Image.new("RGBA", raw.size, (*slate_rgb, 255))
        return Image.alpha_composite(bg_im, raw).convert("RGB")

    def _draw_dashed_line(draw_obj, x0, y0, x1, y1, color=(130, 212, 255), width=2, dash=8, gap=6):
        dx_l, dy_l = x1 - x0, y1 - y0
        dist_l = max(1.0, (dx_l * dx_l + dy_l * dy_l) ** 0.5)
        ux, uy = dx_l / dist_l, dy_l / dist_l
        s = 0.0
        while s < dist_l:
            e = min(dist_l, s + dash)
            draw_obj.line([(x0 + ux * s, y0 + uy * s), (x0 + ux * e, y0 + uy * e)], fill=color, width=width)
            s += dash + gap

    pw, ph = 860, 860
    hdr_h = 56
    cap_h = 36
    pad = 10
    total_w = 4 * pw + 5 * pad
    total_h = hdr_h + cap_h + ph + pad * 2
    sheet = Image.new("RGB", (total_w, total_h), (12, 15, 21))
    draw = ImageDraw.Draw(sheet)
    f_t = _load_font(20)
    f_s = _load_font(14)
    f_l = _load_font(15)
    f_in = _load_font(13)
    f_sm = _load_font(12)
    draw.text((16, 10), title, fill=(246, 222, 150), font=f_t)
    if sub_note:
        draw.text((16, 33), sub_note, fill=(166, 182, 204), font=f_s)

    cols = [
        ("1. TARGET CONCEPT", concept_img, (224, 182, 92)),
        ("2. HERO (OPEN / ARTICULATED)", hero_img, (80, 195, 255)),
        ("3. HONEST MATTE CLAY", clay_img, (205, 214, 228)),
        ("4. EXPLODED / CUTAWAY CLAY", cutaway_img, (92, 218, 138)),
    ]
    for i, (lbl, p, col) in enumerate(cols):
        x = pad + i * (pw + pad)
        y = hdr_h
        if i == 3 and inset_cutaway_img is not None and Path(inset_cutaway_img).is_file():
            slate = (34, 41, 52)
            tile = Image.new("RGB", (pw, ph), slate)
            td = ImageDraw.Draw(tile)
            has_detail = (detail_cutaway_img is not None and Path(detail_cutaway_img).is_file())
            has_detail_2 = (has_detail and detail_cutaway_img_2 is not None and Path(detail_cutaway_img_2).is_file())
            has_detail_3 = (has_detail_2 and detail_cutaway_img_3 is not None and Path(detail_cutaway_img_3).is_file())
            top_h = 398 if has_detail_3 else (416 if has_detail_2 else 446)
            bot_h = ph - top_h - 24

            def _draw_pane_callouts(ox: int, oy: int, pw_p: int, ph_p: int, items, font_use=f_in):
                if not items:
                    return
                for tx_f, ty_f, lx_f, ly_f, label_t in items:
                    px_t, py_t = int(ox + tx_f * pw_p), int(oy + ty_f * ph_p)
                    px_l, py_l = int(ox + lx_f * pw_p), int(oy + ly_f * ph_p)
                    td.line([(px_l, py_l), (px_t, py_t)], fill=(250, 224, 132), width=2)
                    td.ellipse([px_t - 3, py_t - 3, px_t + 3, py_t + 3], fill=(40, 232, 128), outline=(14, 18, 24))
                    bb = td.textbbox((0, 0), label_t, font=font_use)
                    tw_b, th_b = bb[2] - bb[0], bb[3] - bb[1]
                    bx0 = max(ox + 4, min(ox + pw_p - tw_b - 8, px_l - tw_b // 2))
                    by0 = max(oy + 4, min(oy + ph_p - th_b - 6, py_l - th_b // 2))
                    td.rectangle([bx0 - 3, by0 - 2, bx0 + tw_b + 4, by0 + th_b + 3], fill=(14, 19, 27), outline=(246, 208, 114), width=1)
                    td.text((bx0 + 1, by0), label_t, fill=(252, 236, 174), font=font_use)

            # Zone A: Exact alpha-cropped Exploded Sub-Assemblies + Dashed Explosion Vectors + Numbered Part Callouts + Unified Legend
            im_tc = _rgba_tight_crop_on_slate(p, slate_rgb=slate, pad_frac=0.045)
            sc_e = min((pw - 24) / im_tc.width, (top_h - 32) / im_tc.height)
            ew, eh = max(1, int(im_tc.width * sc_e)), max(1, int(im_tc.height * sc_e))
            im_e = im_tc.resize((ew, eh), Image.Resampling.LANCZOS)
            tile.paste(im_e, ((pw - ew) // 2, 24 + (top_h - 24 - eh) // 2))
            if axes_4a:
                for x0f, y0f, x1f, y1f in axes_4a:
                    _draw_dashed_line(td, int(x0f * pw), int(24 + y0f * (top_h - 24)), int(x1f * pw), int(24 + y1f * (top_h - 24)), color=(138, 218, 255), width=2, dash=7, gap=5)
            _draw_pane_callouts(0, 24, pw, top_h - 24, callouts_4a, font_use=f_sm)

            td.rectangle([0, 0, pw, 24], fill=(16, 20, 28))
            td.text((10, 5), "A. EXPLODED ASSEMBLY", fill=(140, 212, 255), font=f_sm)
            # 100% UNIFIED NON-CONFLICTING ROLE LEGEND ACROSS 4A, 4B, 4C & 4D!
            lx = pw - 524
            for l_txt, l_col, l_w in (
                ("STATIC (CUT=RED)", (214, 46, 36), 148),
                ("MOVING (CUT=BLUE)", (46, 154, 244), 154),
                ("CORE/LINER", (236, 178, 52), 110),
                (legend_pin_label, (40, 224, 118), 106),
            ):
                td.rectangle([lx, 7, lx + 10, 17], fill=l_col)
                td.text((lx + 14, 5), l_txt, fill=(222, 232, 244), font=f_sm)
                lx += l_w

            # Zone B + Zone C (+ optional Zone D & Zone E multi-plane joint cutaways!):
            y_cut = top_h
            if has_detail_3:
                # 5-pane Weta engineering bay: 4B Full Section (Left 42%) | 4C Primary Macro (Top-Right 58%) | 4D (Bottom-Mid 29%) + 4E (Bottom-Right 29%)!
                split_x = int(pw * 0.42)
                rw_avail = pw - split_x
                split_x2 = split_x + rw_avail // 2
                w_d = split_x2 - split_x
                w_e = pw - split_x2
                mid_y = y_cut + int((ph - y_cut) * 0.52)
                td.rectangle([0, y_cut, pw, y_cut + 22], fill=(16, 26, 22))
                td.rectangle([split_x, mid_y, pw, mid_y + 22], fill=(20, 24, 34))
                td.line([(0, y_cut), (pw, y_cut)], fill=(92, 218, 138), width=2)
                td.line([(split_x, y_cut), (split_x, ph)], fill=(92, 218, 138), width=2)
                td.line([(split_x, mid_y), (pw, mid_y)], fill=(92, 218, 138), width=2)
                td.line([(split_x2, mid_y), (split_x2, ph)], fill=(92, 218, 138), width=2)
                td.text((6, y_cut + 4), "B. FULL SECTION (UNIFIED KEY)", fill=(120, 238, 166), font=f_sm)
                td.text((split_x + 8, y_cut + 4), detail_caption, fill=(248, 192, 120), font=f_sm)
                td.text((split_x + 6, mid_y + 4), detail_caption_2, fill=(148, 216, 255), font=f_sm)
                td.text((split_x2 + 6, mid_y + 4), detail_caption_3, fill=(242, 186, 255), font=f_sm)

                # Paste 4B (Left)
                ins_l = _rgba_tight_crop_on_slate(Path(inset_cutaway_img), slate_rgb=slate, pad_frac=0.03)
                bh_l = ph - (y_cut + 22) - 20
                sc_l = min((split_x - 8) / ins_l.width, (bh_l - 4) / ins_l.height)
                lw_i, lh_i = max(1, int(ins_l.width * sc_l)), max(1, int(ins_l.height * sc_l))
                tile.paste(ins_l.resize((lw_i, lh_i), Image.Resampling.LANCZOS), ((split_x - lw_i) // 2, y_cut + 22 + (bh_l - lh_i) // 2))

                # Paste 4C (Top-Right)
                ins_r1 = _rgba_tight_crop_on_slate(Path(detail_cutaway_img), slate_rgb=slate, pad_frac=0.03)
                bh_r1 = mid_y - (y_cut + 22) - 18
                sc_r1 = min((rw_avail - 10) / ins_r1.width, (bh_r1 - 4) / ins_r1.height)
                r1w, r1h = max(1, int(ins_r1.width * sc_r1)), max(1, int(ins_r1.height * sc_r1))
                tile.paste(ins_r1.resize((r1w, r1h), Image.Resampling.LANCZOS), (split_x + (rw_avail - r1w) // 2, y_cut + 22 + (bh_r1 - r1h) // 2))

                # Paste 4D (Bottom-Mid)
                ins_r2 = _rgba_tight_crop_on_slate(Path(detail_cutaway_img_2), slate_rgb=slate, pad_frac=0.03)
                bh_r2 = ph - (mid_y + 22) - 20
                sc_r2 = min((w_d - 8) / ins_r2.width, (bh_r2 - 4) / ins_r2.height)
                r2w, r2h = max(1, int(ins_r2.width * sc_r2)), max(1, int(ins_r2.height * sc_r2))
                tile.paste(ins_r2.resize((r2w, r2h), Image.Resampling.LANCZOS), (split_x + (w_d - r2w) // 2, mid_y + 22 + (bh_r2 - r2h) // 2))

                # Paste 4E (Bottom-Right)
                ins_r3 = _rgba_tight_crop_on_slate(Path(detail_cutaway_img_3), slate_rgb=slate, pad_frac=0.03)
                sc_r3 = min((w_e - 8) / ins_r3.width, (bh_r2 - 4) / ins_r3.height)
                r3w, r3h = max(1, int(ins_r3.width * sc_r3)), max(1, int(ins_r3.height * sc_r3))
                tile.paste(ins_r3.resize((r3w, r3h), Image.Resampling.LANCZOS), (split_x2 + (w_e - r3w) // 2, mid_y + 22 + (bh_r2 - r3h) // 2))

                f_xs = _load_font(11)
                _draw_pane_callouts(0, y_cut + 22, split_x, bh_l, callouts_4b, font_use=f_xs)
                _draw_pane_callouts(split_x, y_cut + 22, rw_avail, bh_r1, callouts_4c, font_use=f_xs)
                _draw_pane_callouts(split_x, mid_y + 22, w_d, bh_r2, callouts_4d, font_use=f_xs)
                _draw_pane_callouts(split_x2, mid_y + 22, w_e, bh_r2, callouts_4e, font_use=f_xs)
                if print_dir_4c:
                    ax_x = pw - 20
                    td.line([(ax_x, y_cut + 64), (ax_x, y_cut + 34)], fill=(40, 232, 128), width=2)
                    td.polygon([(ax_x, y_cut + 30), (ax_x - 5, y_cut + 39), (ax_x + 5, y_cut + 39)], fill=(40, 232, 128))
                    td.text((ax_x - 42, y_cut + 67), "PRINT +Z", fill=(120, 238, 166), font=f_xs)

                td.rectangle([0, ph - 20, split_x, ph], fill=(16, 22, 30))
                if spec_badge_4b:
                    td.text((6, ph - 16), spec_badge_4b, fill=(184, 228, 200), font=f_xs)
                if spec_badge_4c:
                    td.rectangle([split_x + 1, mid_y - 18, pw, mid_y], fill=(16, 22, 30))
                    td.text((split_x + 8, mid_y - 15), spec_badge_4c, fill=(248, 210, 148), font=f_xs)
                td.rectangle([split_x + 1, ph - 20, split_x2, ph], fill=(16, 22, 30))
                if spec_badge_4d:
                    td.text((split_x + 6, ph - 16), spec_badge_4d, fill=(164, 224, 255), font=f_xs)
                td.rectangle([split_x2 + 1, ph - 20, pw, ph], fill=(16, 22, 30))
                if spec_badge_4e:
                    td.text((split_x2 + 6, ph - 16), spec_badge_4e, fill=(242, 198, 255), font=f_xs)
                td.line([(split_x, y_cut), (split_x, ph)], fill=(92, 218, 138), width=2)
                td.line([(split_x2, mid_y), (split_x2, ph)], fill=(92, 218, 138), width=2)
            elif has_detail_2:
                # 3-pane bottom engineering bay: 4B Full Section (Left 46%) | 4C Primary Macro (Top-Right 54%) + 4D Secondary Macro (Bottom-Right 54%)!
                split_x = int(pw * 0.46)
                rw_avail = pw - split_x
                mid_y = y_cut + int((ph - y_cut) * 0.54)
                td.rectangle([0, y_cut, pw, y_cut + 22], fill=(16, 26, 22))
                td.rectangle([split_x, mid_y, pw, mid_y + 22], fill=(22, 24, 34))
                td.line([(0, y_cut), (pw, y_cut)], fill=(92, 218, 138), width=2)
                td.line([(split_x, y_cut), (split_x, ph)], fill=(92, 218, 138), width=2)
                td.line([(split_x, mid_y), (pw, mid_y)], fill=(92, 218, 138), width=2)
                td.text((8, y_cut + 4), "B. FULL SECTION (UNIFIED KEY)", fill=(120, 238, 166), font=f_sm)
                td.text((split_x + 8, y_cut + 4), detail_caption, fill=(248, 192, 120), font=f_sm)
                td.text((split_x + 8, mid_y + 4), detail_caption_2, fill=(148, 216, 255), font=f_sm)

                # Paste 4B (Left)
                ins_l = _rgba_tight_crop_on_slate(Path(inset_cutaway_img), slate_rgb=slate, pad_frac=0.03)
                bh_l = ph - (y_cut + 22) - 20
                sc_l = min((split_x - 10) / ins_l.width, (bh_l - 4) / ins_l.height)
                lw_i, lh_i = max(1, int(ins_l.width * sc_l)), max(1, int(ins_l.height * sc_l))
                tile.paste(ins_l.resize((lw_i, lh_i), Image.Resampling.LANCZOS), ((split_x - lw_i) // 2, y_cut + 22 + (bh_l - lh_i) // 2))

                # Paste 4C (Top-Right)
                ins_r1 = _rgba_tight_crop_on_slate(Path(detail_cutaway_img), slate_rgb=slate, pad_frac=0.03)
                bh_r1 = mid_y - (y_cut + 22) - 18
                sc_r1 = min((rw_avail - 10) / ins_r1.width, (bh_r1 - 4) / ins_r1.height)
                r1w, r1h = max(1, int(ins_r1.width * sc_r1)), max(1, int(ins_r1.height * sc_r1))
                tile.paste(ins_r1.resize((r1w, r1h), Image.Resampling.LANCZOS), (split_x + (rw_avail - r1w) // 2, y_cut + 22 + (bh_r1 - r1h) // 2))

                # Paste 4D (Bottom-Right)
                ins_r2 = _rgba_tight_crop_on_slate(Path(detail_cutaway_img_2), slate_rgb=slate, pad_frac=0.03)
                bh_r2 = ph - (mid_y + 22) - 20
                sc_r2 = min((rw_avail - 10) / ins_r2.width, (bh_r2 - 4) / ins_r2.height)
                r2w, r2h = max(1, int(ins_r2.width * sc_r2)), max(1, int(ins_r2.height * sc_r2))
                tile.paste(ins_r2.resize((r2w, r2h), Image.Resampling.LANCZOS), (split_x + (rw_avail - r2w) // 2, mid_y + 22 + (bh_r2 - r2h) // 2))

                _draw_pane_callouts(0, y_cut + 22, split_x, bh_l, callouts_4b, font_use=f_sm)
                _draw_pane_callouts(split_x, y_cut + 22, rw_avail, bh_r1, callouts_4c, font_use=f_sm)
                _draw_pane_callouts(split_x, mid_y + 22, rw_avail, bh_r2, callouts_4d, font_use=f_sm)
                if print_dir_4c:
                    ax_x = pw - 22
                    td.line([(ax_x, y_cut + 66), (ax_x, y_cut + 34)], fill=(40, 232, 128), width=2)
                    td.polygon([(ax_x, y_cut + 30), (ax_x - 5, y_cut + 39), (ax_x + 5, y_cut + 39)], fill=(40, 232, 128))
                    td.text((ax_x - 42, y_cut + 69), "PRINT +Z", fill=(120, 238, 166), font=f_sm)

                # Footers for 4B, 4C, and 4D
                td.rectangle([0, ph - 20, split_x, ph], fill=(16, 22, 30))
                if spec_badge_4b:
                    td.text((6, ph - 16), spec_badge_4b, fill=(184, 228, 200), font=f_sm)
                if spec_badge_4c:
                    td.rectangle([split_x + 1, mid_y - 18, pw, mid_y], fill=(16, 22, 30))
                    td.text((split_x + 8, mid_y - 15), spec_badge_4c, fill=(248, 210, 148), font=f_sm)
                td.rectangle([split_x + 1, ph - 20, pw, ph], fill=(16, 22, 30))
                if spec_badge_4d:
                    td.text((split_x + 8, ph - 16), spec_badge_4d, fill=(164, 224, 255), font=f_sm)
                td.line([(split_x, y_cut), (split_x, ph)], fill=(92, 218, 138), width=2)
            elif has_detail:
                split_x = int(pw * 0.50)
                td.rectangle([0, y_cut, pw, y_cut + 24], fill=(16, 26, 22))
                td.line([(0, y_cut), (pw, y_cut)], fill=(92, 218, 138), width=2)
                td.line([(split_x, y_cut), (split_x, ph)], fill=(92, 218, 138), width=2)
                td.text((10, y_cut + 5), "B. FULL SECTION (UNIFIED ROLE KEY)", fill=(120, 238, 166), font=f_in)
                td.text((split_x + 10, y_cut + 5), detail_caption, fill=(248, 192, 120), font=f_in)

                ins_l = _rgba_tight_crop_on_slate(Path(inset_cutaway_img), slate_rgb=slate, pad_frac=0.03)
                sc_l = min((split_x - 10) / ins_l.width, (bot_h - 22) / ins_l.height)
                lw_i, lh_i = max(1, int(ins_l.width * sc_l)), max(1, int(ins_l.height * sc_l))
                tile.paste(ins_l.resize((lw_i, lh_i), Image.Resampling.LANCZOS), ((split_x - lw_i) // 2, y_cut + 24 + (bot_h - 20 - lh_i) // 2))

                ins_r = _rgba_tight_crop_on_slate(Path(detail_cutaway_img), slate_rgb=slate, pad_frac=0.03)
                rw_avail = pw - split_x
                sc_r = min((rw_avail - 10) / ins_r.width, (bot_h - 22) / ins_r.height)
                rw_i, rh_i = max(1, int(ins_r.width * sc_r)), max(1, int(ins_r.height * sc_r))
                tile.paste(ins_r.resize((rw_i, rh_i), Image.Resampling.LANCZOS), (split_x + (rw_avail - rw_i) // 2, y_cut + 24 + (bot_h - 20 - rh_i) // 2))

                _draw_pane_callouts(0, y_cut + 24, split_x, bot_h - 20, callouts_4b, font_use=f_in)
                _draw_pane_callouts(split_x, y_cut + 24, rw_avail, bot_h - 20, callouts_4c, font_use=f_in)
                if print_dir_4c:
                    ax_x = pw - 22
                    td.line([(ax_x, y_cut + 74), (ax_x, y_cut + 38)], fill=(40, 232, 128), width=2)
                    td.polygon([(ax_x, y_cut + 34), (ax_x - 5, y_cut + 43), (ax_x + 5, y_cut + 43)], fill=(40, 232, 128))
                    td.text((ax_x - 42, y_cut + 78), "PRINT +Z", fill=(120, 238, 166), font=f_in)

                if spec_badge_4b or spec_badge_4c:
                    td.rectangle([0, ph - 20, pw, ph], fill=(16, 22, 30))
                    td.line([(split_x, ph - 20), (split_x, ph)], fill=(92, 218, 138), width=2)
                    if spec_badge_4b:
                        td.text((8, ph - 16), spec_badge_4b, fill=(184, 228, 200), font=f_sm)
                    if spec_badge_4c:
                        td.text((split_x + 8, ph - 16), spec_badge_4c, fill=(248, 210, 148), font=f_sm)
            else:
                td.rectangle([0, y_cut, pw, y_cut + 24], fill=(16, 26, 22))
                td.line([(0, y_cut), (pw, y_cut)], fill=(92, 218, 138), width=2)
                td.text((10, y_cut + 5), "B. ORTHOGONAL SECTION CUTAWAY (TERRACOTTA = SLICED SOLID WALL · 0.000 mm³ OVERLAP)", fill=(120, 238, 166), font=f_sm)
                ins = _rgba_tight_crop_on_slate(Path(inset_cutaway_img), slate_rgb=slate, pad_frac=0.04)
                sc_c = min((pw - 16) / ins.width, (bot_h - 8) / ins.height)
                cw, ch = max(1, int(ins.width * sc_c)), max(1, int(ins.height * sc_c))
                tile.paste(ins.resize((cw, ch), Image.Resampling.LANCZOS), ((pw - cw) // 2, y_cut + 24 + (bot_h - ch) // 2))
        else:
            im = Image.open(p).convert("RGB")
            sc = min((pw - 4) / im.width, (ph - 4) / im.height)
            nw, nh = max(1, int(im.width * sc)), max(1, int(im.height * sc))
            r = im.resize((nw, nh), Image.Resampling.LANCZOS)
            tile = Image.new("RGB", (pw, ph), (16, 19, 26))
            tile.paste(r, ((pw - nw) // 2, (ph - nh) // 2))
        sheet.paste(tile, (x, y + cap_h))
        draw.rectangle([x, y, x + pw, y + cap_h + ph], outline=col, width=2)
        draw.text((x + 12, y + 8), lbl, fill=col, font=f_l)

    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_path, quality=92)
    return out_path


if __name__ == "__main__":
    import sys

    if "--" in sys.argv:
        try:
            import bpy  # noqa: F401
        except ImportError:
            raise SystemExit("Run mech_render.py via Blender --python")
        jp = Path(sys.argv[sys.argv.index("--") + 1])
        data = json.loads(jp.read_text(encoding="utf-8"))
        for idx, job in enumerate(data["jobs"], 1):
            print(f"[MECH-RENDER] ({idx}/{len(data['jobs'])}) {Path(job['out_png']).name} ...", flush=True)
            _blender_render_panel(job)
