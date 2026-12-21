"""
Explicit Backward-Compatibility Import Resolver (`cosplaydad.compat`)
=====================================================================
After reorganizing the 189-file `scripts/` directory into the installable
`cosplaydad` package (`cosplaydad/cad/`, `cosplaydad/ops/`, etc.), `models/`,
and `labs/`, some existing model builders, generators, and archived R&D scripts
still import legacy top-level module names (e.g., `import cap_primitives_lib`,
`import path_config`, `from build_mw42_v4_armored_250mm_proto import ...`).

This module installs a tiny, explicit allowlist `MetaPathFinder` that ONLY
handles known relocated CosplayDad3D module names — never stdlib or third-party
packages — and delegates directly to the canonical module object so `mock.patch`
and `isinstance` behave identically everywhere.
"""

from __future__ import annotations

import importlib
import importlib.abc
import importlib.machinery
import importlib.util
import sys
from pathlib import Path
from typing import Dict

from cosplaydad.config import find_workspace_root

# Legacy top-level module name -> canonical dotted `cosplaydad.*` module path
CANONICAL_MODULE_ALIASES: Dict[str, str] = {
    # Config
    "path_config": "cosplaydad.config",
    # Core CAD QA & Hardware
    "manifold_seal_utils": "cosplaydad.cad.mesh_qa",
    "preprint_qa_gate": "cosplaydad.cad.preprint_qa",
    "audit_3mf_build_plate": "cosplaydad.cad.plate_audit",
    "blender_auto_decimate": "cosplaydad.cad.decimate",
    "cosplaydad_maker_mark": "cosplaydad.cad.maker_mark",
    "cosplaydad_mask_buckle": "cosplaydad.cad.mask_buckle",
    "embercore_led_layers": "cosplaydad.cad.led_layers",
    "inject_bambu_plate_thumbnails": "cosplaydad.cad.bambu_thumbnails",
    "upgrade_3mfs_native_bambu": "cosplaydad.cad.bambu_upgrade",
    "seal_all_models_watertight": "cosplaydad.cad.seal_all",
    # Promoted CAD Geometry SDK libs
    "cap_primitives_lib": "cosplaydad.cad.libs.cap_primitives",
    "filigree_primitives_lib": "cosplaydad.cad.libs.filigree_primitives",
    "organic_morphogenesis_lib": "cosplaydad.cad.libs.organic_morphogenesis",
    "steampunk_clockwork_lib": "cosplaydad.cad.libs.steampunk_clockwork",
    "clockwork_horology_lib": "cosplaydad.cad.libs.clockwork_horology",
    "norse_knotwork_lib": "cosplaydad.cad.libs.norse_knotwork",
    "scifi_mecha_lib": "cosplaydad.cad.libs.scifi_mecha",
    "gothic_cathedral_lib": "cosplaydad.cad.libs.gothic_cathedral",
    "celtic_knotwork_weave_lib": "cosplaydad.cad.libs.celtic_knotwork_weave",
    "dagger_geometry": "cosplaydad.cad.libs.dagger_geometry",
    # Promoted Staff Platform Kernel
    "build_embercore_modular_staff_kit": "cosplaydad.cad.staff.modular_staff_kit",
    "build_mw42_wrapped_staff_sections": "cosplaydad.cad.staff.wrapped_sections",
    "build_mw42_v4_armored_250mm_proto": "cosplaydad.cad.staff.armored_250mm_kernel",
    # Promoted Armor Forge Stack & Surgery
    "embercore_v3_engine": "cosplaydad.cad.armor.embercore_v3_engine",
    "embercore_armor_forge": "cosplaydad.cad.armor.armor_forge_base",
    "embercore_v2_vsheet_forge": "cosplaydad.cad.armor.v2_vsheet_base",
    "embercore_v3_rule_grammar_forge": "cosplaydad.cad.armor.v3_rule_grammar_forge",
    "embercore_v4_organic_morphogenesis_forge": "cosplaydad.cad.armor.v4_organic_forge",
    "embercore_v5_unified_switch_forge": "cosplaydad.cad.armor.v5_unified_switch_forge",
    "mw49_druid_10cycle_forge": "cosplaydad.cad.armor.mw49_druid_forge",
    "v7_celtic_woven_10round_forge": "cosplaydad.cad.armor.v7_celtic_forge",
    "v8_silhouette_subunits_forge": "cosplaydad.cad.armor.v8_silhouette_forge",
    "slim_and_unpinch_bracer": "cosplaydad.cad.armor.bracer_slimmer",
    "slim_shoulder_pauldron": "cosplaydad.cad.armor.pauldron_slimmer",
    "batch_slim_all_bracers": "cosplaydad.cad.armor.batch_slim_bracers",
    "stamp_armor_maker_mark": "cosplaydad.cad.armor.stamp_armor_mark",
    # Media & Covers
    "emberstage_ingest": "cosplaydad.media.emberstage_ingest",
    "cover_style_engine": "cosplaydad.media.cover_style_engine",
    "refresh_makerworld_covers_v2": "cosplaydad.media.refresh_covers",
    "polish_makerworld_bases_images": "cosplaydad.media.polish_bases",
    # Publishing
    "build_makerworld_primed": "cosplaydad.publishing.primed_builder",
    "promote_primed_to_ready": "cosplaydad.publishing.promote",
    "build_facebook_community_ready": "cosplaydad.publishing.facebook_community",
    "stamp_makerworld_url": "cosplaydad.publishing.url_stamper",
    "build_franchise_showcases": "cosplaydad.publishing.franchise_showcases",
    "build_specialty_showcases": "cosplaydad.publishing.specialty_showcases",
    "build_mounting_guide_pdf": "cosplaydad.publishing.mounting_guide_pdf",
    "plan_print_batches": "cosplaydad.publishing.print_batch_planner",
    # Catalog
    "sync_support_catalog": "cosplaydad.catalog.sync_support",
    "sync_cosplay_catalog": "cosplaydad.catalog.sync_cosplay",
    # Ops
    "mw_pipeline": "cosplaydad.ops.mw_pipeline",
    "cms_manager": "cosplaydad.ops.cms_manager",
    "command_center": "cosplaydad.ops.command_center",
    "support_forum": "cosplaydad.ops.support_forum",
    "open_folder_protocol": "cosplaydad.ops.open_folder_protocol",
}

# Legacy top-level script name -> relative file path inside repo (for model/lab cross-imports)
FILE_MODULE_ALIASES: Dict[str, str] = {
    # Promoted models still imported by other builders
    "build_mw42_v4_living_bronze_7pack": "models/embercore_staffs/build_mw42_v4_living_bronze_7pack.py",
    "build_mw42_v5_round3_masterpieces": "models/embercore_staffs/build_mw42_v5_round3_masterpieces.py",
    "build_mw42_v6_round2_legendary": "models/embercore_staffs/build_mw42_v6_round2_legendary.py",
    "build_mw42_v7_round2_grandfinale": "models/embercore_staffs/build_mw42_v7_round2_grandfinale.py",
    "build_mw42_v8_round2_gripsafe_masterpieces": "models/embercore_staffs/build_mw42_v8_round2_gripsafe_masterpieces.py",
    "build_mw42_v11_steampunk_r4": "models/embercore_staffs/build_mw42_v11_steampunk_r4.py",
    "build_embercore_v4_organic_lab_r3": "models/embercore_bracers/build_embercore_v4_organic_lab_r3.py",
    "build_mw95_v5_sawtooth": "models/hero_props/build_mw95_v5_sawtooth.py",
    "build_mw225_bambu_3mfs": "models/hero_props/build_mw225_bambu_3mfs.py",
    "build_mw212_bambu_3mf": "models/hero_props/build_mw212_bambu_3mf.py",
    "build_embercore_v3_bambu_3mfs": "models/hero_props/build_embercore_v3_bambu_3mfs.py",
    # Shared helper modules archived from intermediate R&D rounds
    "build_flat_cap_studies": "labs/archive/mw42_staff_rd/build_flat_cap_studies.py",
    "build_flat_cap_studies_batch2": "labs/archive/mw42_staff_rd/build_flat_cap_studies_batch2.py",
    "build_flat_filigree_panel_study": "labs/archive/mw42_staff_rd/build_flat_filigree_panel_study.py",
    "build_flat_filigree_studies": "labs/archive/mw42_staff_rd/build_flat_filigree_studies.py",
    "build_mw42_v43_ab_living_bronze": "labs/archive/mw42_staff_rd/build_mw42_v43_ab_living_bronze.py",
    "build_mw42_v5_nextlevel_lab": "labs/archive/mw42_staff_rd/build_mw42_v5_nextlevel_lab.py",
    "build_mw42_v5_round2_breakthroughs": "labs/archive/mw42_staff_rd/build_mw42_v5_round2_breakthroughs.py",
    "build_mw42_v6_beyond_nextlevel_lab": "labs/archive/mw42_staff_rd/build_mw42_v6_beyond_nextlevel_lab.py",
    "build_mw42_v7_nextfrontier_lab": "labs/archive/mw42_staff_rd/build_mw42_v7_nextfrontier_lab.py",
    "build_mw42_v8_worldgenres_gripsafe": "labs/archive/mw42_staff_rd/build_mw42_v8_worldgenres_gripsafe.py",
    "build_embercore_v4_organic_lab_r1": "labs/archive/armor_bracer_rd/build_embercore_v4_organic_lab_r1.py",
    "build_embercore_v5_solid_lab_r1": "labs/archive/armor_bracer_rd/build_embercore_v5_solid_lab_r1.py",
    "build_embercore_v5_solid_lab_r2": "labs/archive/armor_bracer_rd/build_embercore_v5_solid_lab_r2.py",
    "run_mw49_cycles_c04_c06": "labs/archive/armor_bracer_rd/run_mw49_cycles_c04_c06.py",
    "build_mw95_v4_1light_umbrellas": "labs/archive/mw95_dragon_rd/build_mw95_v4_1light_umbrellas.py",
    "build_mw95_v4_bambu_3mfs": "labs/archive/mw95_dragon_rd/build_mw95_v4_bambu_3mfs.py",
    # Franchise core helper used by multiplate packers
    "build_mw100_bambu_3mf": "scripts/franchises/build_mw100_bambu_3mf.py",
    "blitz_cad_qa": "generators/viral_makerworld_suite/blitz_cad_qa.py",
}


class _AliasLoader(importlib.abc.Loader):
    def __init__(self, target_name: str) -> None:
        self.target_name = target_name

    def create_module(self, spec):  # type: ignore[override]
        mod = importlib.import_module(self.target_name)
        sys.modules[spec.name] = mod
        return mod

    def exec_module(self, module) -> None:  # type: ignore[override]
        # Target module was already executed by `importlib.import_module`.
        return None


class _CosplayDadLegacyFinder(importlib.abc.MetaPathFinder):
    """Resolves allowlisted legacy module names to their reorganized locations."""

    def find_spec(self, fullname: str, path=None, target=None):  # type: ignore[override]
        if fullname in CANONICAL_MODULE_ALIASES:
            return importlib.machinery.ModuleSpec(
                fullname, _AliasLoader(CANONICAL_MODULE_ALIASES[fullname])
            )
        if fullname in FILE_MODULE_ALIASES:
            fpath = find_workspace_root() / FILE_MODULE_ALIASES[fullname]
            if fpath.exists():
                return importlib.util.spec_from_file_location(fullname, str(fpath))
        return None


_INSTALLED = False


def install_legacy_import_aliases() -> None:
    """Idempotently register `_CosplayDadLegacyFinder` on `sys.meta_path`."""
    global _INSTALLED
    if _INSTALLED:
        return
    if not any(isinstance(f, _CosplayDadLegacyFinder) for f in sys.meta_path):
        # Insert ahead of PathFinder so allowlisted legacy top-level names ALWAYS resolve
        # to the exact canonical `cosplaydad.*` singleton (preventing duplicate module loads
        # when legacy files add subpackage directories to sys.path).
        sys.meta_path.insert(0, _CosplayDadLegacyFinder())
    _INSTALLED = True
