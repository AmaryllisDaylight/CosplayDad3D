#!/usr/bin/env python3
"""
`url_stamper.py` drop-in patch builder (seo_sprint_03_links_hub)
================================================================
Wave A may NOT edit `cosplaydad/publishing/url_stamper.py`.  Instead this module builds the
exact patched source (anchored string surgery that fails loudly if upstream drifts) so that:

* the sprint tests can import and *run* the patched stamper against temp dirs (proving the
  drop-in works end-to-end with the real `update_bio_link_hub_html` / `remove_bio_link_hub_card`), and
* `seo_sprint_07_integrate` gets a ready unified diff (`url_stamper_integration.diff`).

Patch summary:
1. Import hub hooks (`card_meta_from_specs`, `upgrade_existing_links_html`, `load_registry_models`).
2. `_card_meta_for_specs()` delegates to the deterministic 8-Collection classifier
   (fixes `MW_265` "Wearable Cosplay STL" / `MW_93` "Workshop Utility Suite").
3. New `_seo_upgrade_hub_html()`; applied in `_mirror_hub_html_to_pwa`, `update_bio_link_hub_html`
   and `remove_bio_link_hub_card` so every stamp re-renders the categorized SEO hub
   (canonical/OG/JSON-LD never regress; registry URL wins over stale card URLs).
"""

from __future__ import annotations

import difflib
import re
from pathlib import Path
from typing import Dict, Optional

HERE = Path(__file__).resolve().parent
WORKSPACE = HERE.parents[2]
URL_STAMPER_PATH = WORKSPACE / "cosplaydad" / "publishing" / "url_stamper.py"

PROMOTED_IMPORT = (
    "from cosplaydad.publishing.links_hub_seo import (\n"
    "    card_meta_from_specs,\n"
    "    load_registry_models,\n"
    "    upgrade_existing_links_html,\n"
    ")\n"
)
SANDBOX_IMPORT = (
    "from links_hub_seo import (  # seo_sprint_03 sandbox import (sys.path set by caller)\n"
    "    card_meta_from_specs,\n"
    "    load_registry_models,\n"
    "    upgrade_existing_links_html,\n"
    ")\n"
)

_NEW_CARD_META = '''def _card_meta_for_specs(specs, dm_keyword: str, folder_name: str = "") -> tuple[str, str, str]:
    """Return `(emoji, tag_line, desc_line)` via the deterministic 8-Collection hub classifier.

    Replaces the old archetype heuristic that mislabeled e.g. MW_265 coasters as
    "Wearable Cosplay STL" and MW_93 Kitsune as "Workshop Utility Suite".
    """
    return card_meta_from_specs(specs, dm_keyword, folder_name=folder_name)


'''

_SEO_UPGRADE_HELPER = '''def _seo_upgrade_hub_html(html_text: str, funnel_dir: Path) -> str:
    """Re-render the hub as the categorized SEO page (canonical, OG, JSON-LD, 8 collections)."""
    reg_models = load_registry_models(Path(funnel_dir) / "live_makerworld_links.json")
    return upgrade_existing_links_html(html_text, registry_models=reg_models)


def _mirror_hub_html_to_pwa('''


class PatchAnchorError(RuntimeError):
    pass


def _replace_once(src: str, old: str, new: str, label: str) -> str:
    n = src.count(old)
    if n != 1:
        raise PatchAnchorError(f"[{label}] expected exactly 1 anchor, found {n}: {old[:80]!r}")
    return src.replace(old, new, 1)


def build_patched_url_stamper(source_text: str, *, import_block: str = PROMOTED_IMPORT) -> str:
    """Apply the anchored drop-in patch to `url_stamper.py` source text."""
    s = source_text
    if "_seo_upgrade_hub_html" in s:
        return s  # already patched (idempotent)

    # 1. imports
    s = _replace_once(s, "MAKERWORLD_MODEL_URL_RE = re.compile(", import_block + "\nMAKERWORLD_MODEL_URL_RE = re.compile(",
                      "imports")

    # 2. _card_meta_for_specs -> classifier
    pat = re.compile(r"def _card_meta_for_specs\(specs, dm_keyword: str\).*?(?=ANALYTICS_SCRIPT_TAG = )", re.S)
    if len(pat.findall(s)) != 1:
        raise PatchAnchorError("[card_meta] _card_meta_for_specs block not found exactly once")
    s = pat.sub(lambda _m: _NEW_CARD_META, s, count=1)
    s = _replace_once(s, "emoji, tag_line, desc_line = _card_meta_for_specs(specs, final_kw)",
                      "emoji, tag_line, desc_line = _card_meta_for_specs(specs, final_kw, folder_name=model_dir.name)",
                      "card_meta_call")

    # 3. SEO upgrade helper + call sites
    s = _replace_once(s, "def _mirror_hub_html_to_pwa(", _SEO_UPGRADE_HELPER, "helper")
    s = _replace_once(
        s,
        'content = _strip_retired_velvetcaliper_cards(hub_path.read_text(encoding="utf-8"))',
        'content = _seo_upgrade_hub_html(\n'
        '        _strip_retired_velvetcaliper_cards(hub_path.read_text(encoding="utf-8")), hub_path.parent\n'
        '    )',
        "mirror_call",
    )
    s = _replace_once(s, 'hub_path.write_text(updated_html, encoding="utf-8")',
                      'hub_path.write_text(_seo_upgrade_hub_html(updated_html, funnel_dir), encoding="utf-8")',
                      "update_call")
    s = _replace_once(s, 'hub_path.write_text(cleaned_html, encoding="utf-8")',
                      'hub_path.write_text(_seo_upgrade_hub_html(cleaned_html, funnel_dir), encoding="utf-8")',
                      "remove_call")
    import warnings

    with warnings.catch_warnings():  # upstream docstring has a pre-existing '\P' escape warning
        warnings.simplefilter("ignore")
        compile(s, "url_stamper_patched.py", "exec")
    return s


def unified_diff(original: str, patched: str) -> str:
    return "".join(difflib.unified_diff(
        original.splitlines(keepends=True), patched.splitlines(keepends=True),
        fromfile="a/cosplaydad/publishing/url_stamper.py", tofile="b/cosplaydad/publishing/url_stamper.py"))


def write_integration_artifacts(staging_dir: Path, source_path: Path = URL_STAMPER_PATH) -> Dict[str, Path]:
    """Write `url_stamper_integration.diff` + promoted/sandbox patched previews into staging (read-only source)."""
    staging_dir = Path(staging_dir)
    staging_dir.mkdir(parents=True, exist_ok=True)
    original = Path(source_path).read_text(encoding="utf-8")
    promoted = build_patched_url_stamper(original, import_block=PROMOTED_IMPORT)
    sandbox = build_patched_url_stamper(original, import_block=SANDBOX_IMPORT)
    out = {
        "diff": staging_dir / "url_stamper_integration.diff",
        "promoted": staging_dir / "url_stamper_patched_promoted.py.txt",
        "sandbox": staging_dir / "url_stamper_patched_sandbox.py",
    }
    out["diff"].write_text(unified_diff(original, promoted), encoding="utf-8")
    out["promoted"].write_text(promoted, encoding="utf-8")
    out["sandbox"].write_text(sandbox, encoding="utf-8")
    return out


def load_sandbox_patched_module(staging_dir: Path, module_name: str = "url_stamper_patched_sandbox"):
    """Import the sandbox-patched stamper (requires this sprint dir on sys.path)."""
    import importlib.util
    import sys

    if str(HERE) not in sys.path:
        sys.path.insert(0, str(HERE))
    paths = write_integration_artifacts(staging_dir)
    spec = importlib.util.spec_from_file_location(module_name, paths["sandbox"])
    mod = importlib.util.module_from_spec(spec)  # type: ignore[arg-type]
    assert spec and spec.loader
    import warnings

    with warnings.catch_warnings():
        warnings.simplefilter("ignore", (DeprecationWarning, SyntaxWarning))
        spec.loader.exec_module(mod)  # type: ignore[union-attr]
    return mod


if __name__ == "__main__":  # pragma: no cover
    p = write_integration_artifacts(Path(r"c:\P\CosplayDad3D\_local_blitz_staging\seo_sprint_03_links_hub"))
    for k, v in p.items():
        print(f"[OK] {k}: {v}")
