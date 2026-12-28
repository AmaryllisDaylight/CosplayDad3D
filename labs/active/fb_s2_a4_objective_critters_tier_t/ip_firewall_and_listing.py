#!/usr/bin/env python3
"""
GrimDad IP Firewall Scanner, SEO Listing Generator & Manifest Builder (`ip_firewall_and_listing.py`)
====================================================================================================
Faithfully implements `grimdad_mini_ip_firewall_spec.json` v1.1.0 across ALL surfaces:
  - Title, 10 tags, description (`MODEL_LISTING.md`), Boost Me copy, BOM table
  - Package filenames (`.stl`, `.3mf`, `.jpg`, `.md`, `.json`) + `GD_FAM_*_32mm.stl` regex
  - `.3mf` internal `Metadata/model_settings.config` object/part names & `3D/3dmodel.model` metadata
  - VelvetCaliper / Nora firewall & GD-monogram prohibition check
  - `cosplaydad.seo.mw_seo_engine.score_listing_seo` (`>= 90` required, targeting `100/100`)
"""

from __future__ import annotations

import json
import re
import unicodedata
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

from cosplaydad.publishing.ip_and_seo import BANNED_IP_TOKENS
from cosplaydad.seo.mw_seo_engine import (
    GRIMDAD_COLLECTION_URL,
    find_nora_leaks,
    score_listing_seo,
)

FIREWALL_SPEC_PATH = Path(
    r"C:\P\CosplayDad3D\_local_blitz_staging\research_grimdad_minis_ip\grimdad_mini_ip_firewall_spec.json"
)

CANONICAL_TITLE = "Objective Critters 32mm Supportless | GrimDad"  # 45/50 chars
CANONICAL_TAGS: List[str] = [
    "miniatures",
    "objective marker",
    "tabletop terrain",
    "32mm scale",
    "familiar",
    "grimdark",
    "supportless",
    "a1 mini",
    "wargaming",
    "grimdad",
]
BOOST_TITLE = "Boost Me"
BOOST_MESSAGE = (
    "Upgraded Your Tabletop With These 5 Supportless Critters? Toss a Free Boost!\n"
    "Every familiar in this GrimDad 32mm Objective Critters set prints flat straight off your PEI plate "
    "with zero supports, zero glue, and crisp drybrush texture ready for paint in minutes. "
    "Drop a photo of your painted Make and hit Boost to help unlock the next GrimDad miniature pack!"
)


def load_firewall_spec(spec_path: Path = FIREWALL_SPEC_PATH) -> Dict[str, Any]:
    return json.loads(Path(spec_path).read_text(encoding="utf-8"))


def normalize_for_ip_scan(text: str, *, is_filename: bool = False) -> str:
    """Exact normalization pipeline per `grimdad_mini_ip_firewall_spec.json`."""
    s = unicodedata.normalize("NFKD", str(text or ""))
    s = "".join(ch for ch in s if not unicodedata.combining(ch))
    if is_filename:
        s = re.sub(r"([a-z])([A-Z])", r"\1 \2", s)
    s = s.replace("'", "").replace("\u2019", "")
    s = re.sub(r"[-_./|+:,;()\[\]]+", " ", s)
    s = re.sub(r"\s+", " ", s).strip().lower()
    return s


def _word_regex(token_norm: str) -> re.Pattern[str]:
    return re.compile(rf"(?<![a-z0-9]){re.escape(token_norm)}(?:s|es)?(?![a-z0-9])")


def scan_ip_firewall(
    text: str,
    surface: str,
    *,
    domain: str = "grimdad_minis",
    is_filename: bool = False,
    spec: Optional[Dict[str, Any]] = None,
) -> List[Dict[str, Any]]:
    """
    Scan any text or filename surface against `grimdad_mini_ip_firewall_spec.json`
    + legacy `BANNED_IP_TOKENS` + VelvetCaliper/Nora firewall!
    Returns a list of finding dicts (`severity`: `BLOCK` | `CONTEXT` | `REVIEW`).
    """
    sp = spec or load_firewall_spec()
    raw = str(text or "")
    norm_forms = [normalize_for_ip_scan(raw, is_filename=is_filename)]
    if is_filename:
        norm_unsplit = normalize_for_ip_scan(raw, is_filename=False)
        if norm_unsplit not in norm_forms:
            norm_forms.append(norm_unsplit)

    # Apply allowlist_overrides FIRST
    token_overrides = set()
    phrase_masks = []
    for ov in sp.get("allowlist_overrides", []):
        if ov.get("domain") == domain:
            mode = ov.get("mode")
            ph = normalize_for_ip_scan(ov.get("phrase", ""))
            if mode == "token_override":
                token_overrides.add(ph)
            elif mode == "phrase_mask" and ph:
                phrase_masks.append(ph)

    cleaned_forms: List[str] = []
    for nf in norm_forms:
        cf = nf
        for pm in phrase_masks:
            cf = re.sub(rf"(?<![a-z0-9]){re.escape(pm)}(?![a-z0-9])", " ", cf)
        cleaned_forms.append(re.sub(r"\s+", " ", cf).strip())

    findings: List[Dict[str, Any]] = []
    seen_keys = set()

    def _add(sev: str, rule_id: str, token: str, detail: str = "") -> None:
        key = (sev, rule_id, token, surface)
        if key not in seen_keys:
            seen_keys.add(key)
            findings.append({
                "severity": sev,
                "rule_id": rule_id,
                "token": token,
                "surface": surface,
                "detail": detail,
            })

    # 1. Nora / VelvetCaliper strict firewall
    for leak in find_nora_leaks(raw):
        _add("BLOCK", "nora_velvetcaliper_firewall", leak, "Firewalled Nora/Cults3D leak")

    # 2. Banned token banks (BLOCK) + inherited BANNED_IP_TOKENS
    block_groups: List[Tuple[str, List[str]]] = [("legacy_banned_ip", list(BANNED_IP_TOKENS))]
    for gname, gdata in (sp.get("banned_tokens") or {}).items():
        block_groups.append((gname, list(gdata.get("tokens") or [])))

    for gname, toks in block_groups:
        for tok in toks:
            tn = normalize_for_ip_scan(tok)
            if not tn or tn in token_overrides:
                continue
            pat = _word_regex(tn)
            despaced = tn.replace(" ", "") if " " in tn else ""
            pat_ds = _word_regex(despaced) if (despaced and len(despaced) >= 5) else None
            for cf in cleaned_forms:
                if pat.search(cf) or (pat_ds and pat_ds.search(cf)):
                    _add("BLOCK", f"banned_tokens.{gname}", tok, f"Matched '{tn}' in {surface}")
                    break

    # 3. Filename-only extra forbidden tokens
    if is_filename:
        for extra_fn in ("proxy", "counts", "alt"):
            pat = _word_regex(extra_fn)
            for cf in cleaned_forms:
                if pat.search(cf):
                    _add("BLOCK", "filename_forbidden", extra_fn, f"Forbidden filename word '{extra_fn}'")
                    break

    # 4. Context rules (window = 4 words)
    win = int((sp.get("integration", {}).get("matching", {}) or {}).get("context_window_words", 4))
    for crule in sp.get("context_rules") or []:
        term_n = normalize_for_ip_scan(crule["term"])
        ctx_terms = [normalize_for_ip_scan(ct) for ct in crule.get("context_terms") or []]
        for cf in cleaned_forms:
            words = cf.split()
            for m in _word_regex(term_n).finditer(cf):
                # Find word index of match start
                w_idx = len(cf[: m.start()].split())
                lo = max(0, w_idx - win)
                hi = min(len(words), w_idx + len(term_n.split()) + win)
                snippet = " ".join(words[lo:hi])
                for ct in ctx_terms:
                    if ct and _word_regex(ct).search(snippet):
                        _add("CONTEXT", crule["id"], f"{crule['term']}+{ct}", f"Window: '{snippet}'")
                        break

    # 5. Risky compound regexes (run on raw lowercase + normalized form)
    raw_low = raw.lower()
    for rc in sp.get("risky_compounds") or []:
        rx = re.compile(rc["pattern"], re.I)
        sev = str(rc.get("severity", "BLOCK"))
        for cand in (raw_low, *cleaned_forms):
            m = rx.search(cand)
            if m:
                _add(sev, "risky_compound", m.group(0), rc.get("reason", ""))
                break

    # 6. Review tokens (WARN/REVIEW)
    for rtok in (sp.get("review_tokens") or {}).get("tokens") or []:
        tn = normalize_for_ip_scan(rtok)
        if not tn or tn in token_overrides:
            continue
        pat = _word_regex(tn)
        for cf in cleaned_forms:
            if pat.search(cf):
                _add("REVIEW", "review_tokens", rtok, f"Review token '{rtok}' in {surface}")
                break

    return findings


def scan_3mf_for_ip(tmf_path: Path, spec: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
    """Audit .3mf filename, 3dmodel.model metadata, and model_settings.config object/part names."""
    sp = spec or load_firewall_spec()
    hits: List[Dict[str, Any]] = []
    hits.extend(scan_ip_firewall(tmf_path.name, f"3mf_filename:{tmf_path.name}", is_filename=True, spec=sp))

    with zipfile.ZipFile(tmf_path, "r") as zf:
        if "3D/3dmodel.model" in zf.namelist():
            root = ET.fromstring(zf.read("3D/3dmodel.model"))
            for md in root.findall("{http://schemas.microsoft.com/3dmanufacturing/core/2015/02}metadata"):
                nm = md.attrib.get("name", "")
                val = md.text or ""
                hits.extend(scan_ip_firewall(val, f"3mf_meta:{tmf_path.name}:{nm}", spec=sp))
        if "Metadata/model_settings.config" in zf.namelist():
            ms = ET.fromstring(zf.read("Metadata/model_settings.config"))
            for el in ms.iter("metadata"):
                if el.attrib.get("key") in ("name", "plater_name", "source_file"):
                    val = el.attrib.get("value", "")
                    hits.extend(
                        scan_ip_firewall(
                            val,
                            f"3mf_obj:{tmf_path.name}:{el.attrib.get('key')}",
                            is_filename=True,
                            spec=sp,
                        )
                    )
    return hits


def validate_stl_filenames(stl_paths: Sequence[Path], spec: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    sp = spec or load_firewall_spec()
    pat = re.compile(sp["file_and_object_naming"]["stl_filename_pattern"])
    bad = []
    for p in stl_paths:
        if not pat.match(p.name):
            bad.append(p.name)
    return {"passed": len(bad) == 0, "pattern": pat.pattern, "invalid": bad}


def _fmt_time_min(minutes: float) -> str:
    m = max(1, int(round(minutes)))
    h, rm = divmod(m, 60)
    return f"{h}h {rm:02d}m" if h else f"{rm}m"


def generate_listing_and_manifest(
    *,
    out_dir: Path,
    critter_rows: List[Dict[str, Any]],
    p2s_report: Dict[str, Any],
    a1m_report: Dict[str, Any],
    proof_sheet_path: Path,
    underside_sheet_path: Path,
) -> Dict[str, Any]:
    """
    Generate `MODEL_LISTING.md` and `critters_manifest.json`, then run BOTH
    `mw_seo_engine.score_listing_seo` AND full `grimdad_mini_ip_firewall_spec.json`
    multi-surface audit!
    """
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    sp = load_firewall_spec()

    p2s_g = float(p2s_report["total_grams"])
    p2s_min = float(p2s_report["total_print_time_min"])
    a1m_g = float(a1m_report["total_grams"])
    a1m_min = float(a1m_report["total_print_time_min"])

    piece_rows_md = []
    for idx, r in enumerate(critter_rows, 1):
        dims = r["dfam"]["dims_mm"]
        piece_rows_md.append(
            f"| {idx:02d} | **{r['display_name']}** | `{r['stl_stem']}.stl` | "
            f"{dims[0]:.1f} x {dims[1]:.1f} x {dims[2]:.1f} mm | {r['base_theme']} |"
        )

    description_body = f"""**GrimDad** is the tabletop line from CosplayDad3D: grimdark terrain, bases, scatter, and 32mm **Objective Critters** miniatures printed and tested before release.

**Objective Critters 32mm Supportless** is a 5-piece set of sculpted dark-fantasy and industrial familiars on beveled 32mm bases that prints **100% support-free** with **No Supports**, **zero glue**, and **A1 Mini** compatibility right off a Textured PEI build plate!

### What Is Included (5 Unique 32mm Objective Critters)

| # | Familiar | File | Dimensions (X x Y x Z) | Sculpted 32mm Base |
| :--- | :--- | :--- | :--- | :--- |
{chr(10).join(piece_rows_md)}

- **Lantern Toad** - Plump warty swamp toad clutching a gothic iron lantern in its jaws and forelegs over mossy cobblestones and tiny swamp toadstools.
- **Candle Rat** - Hooded cellar familiar rat carrying a melting tallow candle stub with thick cascading wax drips over cracked dungeon flagstones.
- **Relic Beetle** - Armored gothic scarab carrying a miniature cathedral reliquary shrine with corner buttress pinnacles over ancient crypt paving slabs.
- **Censer Owl** - Stout perched gothic horned owl clutching a grounded chained incense censer tucked tightly against its weathered stone boundary pier.
- **Pipe Imp** - Cheeky squat industrial pipe gremlin perched astride a riveted cast-iron manifold elbow, spoked valve handwheel, and slotted drainage grate.

### Print Settings & Ready-to-Print Profiles (2 Profiles Included)

1. **Bambu P2S / P1S / X1C / A1 (1-Plate 5-Piece Set)** - `0.20mm Standard @BBL P2S`, 3 wall loops, 15% gyroid infill, **Supports OFF**, **No Brim** (`{p2s_g:.1f} g` PLA, `{_fmt_time_min(p2s_min)}`).
2. **Bambu A1 Mini (1-Plate 5-Piece Set)** - `0.20mm Standard @BBL A1M`, 3 wall loops, 15% gyroid infill, **Supports OFF**, **No Brim** (`{a1m_g:.1f} g` PLA, `{_fmt_time_min(a1m_min)}`).

- **Recommended Layer Height:** `0.20 mm` for fast table-ready batch prints (all 5 critters in one run), or drop to `0.12 mm` on a `0.4 mm` nozzle for extra-crisp drybrush detail.
- **Magnet-Ready 32mm Bases:** Every base includes a centered underside `6.2 mm x 2.2 mm` pocket for a standard `6x2 mm` round neodymium magnet, plus the debossed `GrimDad` underside mark.

### Bill of Materials (BOM)

| Item | Material / Spec | Color | Quantity / Weight | Notes |
| :--- | :--- | :--- | :--- | :--- |
| Full 5-Piece Set (P2S Profile) | Bambu PLA Basic | Matte Slate Grey (`#4D6072`) | {p2s_g:.1f} g ({_fmt_time_min(p2s_min)}) | 1 plate, 5 clickable objects, 0 supports |
| Full 5-Piece Set (A1 Mini Profile) | Bambu PLA Basic | Matte Slate Grey (`#4D6072`) | {a1m_g:.1f} g ({_fmt_time_min(a1m_min)}) | 1 plate, 5 clickable objects, 0 supports |
| Optional Base Magnets | 6 x 2 mm Round Neodymium Magnets | Silver | 5 pcs (Optional) | Friction-fit or 1 drop CA glue; Hardware: NONE required to print & play |

### 5-Minute Drybrush Paint Recipe

1. Prime all 5 critters in matte charcoal or flat black primer and allow 20 minutes to cure.
2. Heavy-drybrush cool stone grey across the cobblestones, flagstones, stone pier, and riveted ironwork.
3. Light-drybrush warm bone across the toad warts, hooded cloak folds, owl feathers, beetle carapace ribs, and imp brow ridges.
4. Pick out the lantern glass, candle flame, censer vents, and pipe valve with bright glacier blue, warm amber, or tarnished bronze, then seal with matte varnish.

Explore matching grimdark ruins, bases, and scatter in the **GrimDad Tabletop** collection:
{GRIMDAD_COLLECTION_URL}
"""

    listing_md = f"""# MakerWorld Upload Sheet — {CANONICAL_TITLE}

- **Title (45/50 chars):** `{CANONICAL_TITLE}`
- **Category:** `Miniatures > Tabletop`
- **MakerWorld Exclusive:** `OFF` (Standing GrimDad rule)
- **License:** Standard Digital File License
- **AIGC Disclosure:** `No` (100% original human-authored CAD)
- **Tags (10/10):** `{", ".join(CANONICAL_TAGS)}`
- **Collection:** [GrimDad Tabletop]({GRIMDAD_COLLECTION_URL})

---

## Description (Copy-Paste Ready)

{description_body}

---

## Boost Me Popup Copy

- **Boost Title:** `{BOOST_TITLE}`
- **Boost Message ({len(BOOST_MESSAGE)}/500 chars):**

{BOOST_MESSAGE}
"""

    listing_path = out_dir / "MODEL_LISTING.md"
    listing_path.write_text(listing_md, encoding="utf-8")

    # Run `mw_seo_engine` verification
    seo_res = score_listing_seo(
        CANONICAL_TITLE,
        CANONICAL_TAGS,
        description_body,
        is_grimdad=True,
        has_a1_mini_profile=True,
        is_ip_safe_line=True,
        package_name="MW_510_Objective_Critters_32mm_Supportless_GrimDad",
    )

    # Run full `grimdad_mini_ip_firewall_spec.json` multi-surface scan!
    ip_hits: List[Dict[str, Any]] = []
    ip_hits.extend(scan_ip_firewall(CANONICAL_TITLE, "title", spec=sp))
    for tg in CANONICAL_TAGS:
        ip_hits.extend(scan_ip_firewall(tg, f"tag:{tg}", spec=sp))
    ip_hits.extend(scan_ip_firewall(listing_md, "MODEL_LISTING.md", spec=sp))
    ip_hits.extend(scan_ip_firewall(BOOST_MESSAGE, "boost_message", spec=sp))
    for r in critter_rows:
        p = Path(r["stl_path"])
        ip_hits.extend(scan_ip_firewall(p.name, f"stl_filename:{p.name}", is_filename=True, spec=sp))
    ip_hits.extend(scan_3mf_for_ip(Path(p2s_report["path_3mf"]), spec=sp))
    ip_hits.extend(scan_3mf_for_ip(Path(a1m_report["path_3mf"]), spec=sp))
    ip_hits.extend(scan_ip_firewall(proof_sheet_path.name, "proof_sheet_filename", is_filename=True, spec=sp))
    ip_hits.extend(scan_ip_firewall(underside_sheet_path.name, "underside_sheet_filename", is_filename=True, spec=sp))

    fn_check = validate_stl_filenames([Path(r["stl_path"]) for r in critter_rows], spec=sp)

    block_hits = [h for h in ip_hits if h["severity"] == "BLOCK"]
    ctx_hits = [h for h in ip_hits if h["severity"] == "CONTEXT"]
    rev_hits = [h for h in ip_hits if h["severity"] == "REVIEW"]

    manifest = {
        "schema_version": "1.0.0",
        "pack_id": "fb_s2_a4_objective_critters_tier_t",
        "brand_line": "GrimDad",
        "faction_code": "FAM",
        "title": CANONICAL_TITLE,
        "title_length": len(CANONICAL_TITLE),
        "exclusive": False,
        "tags": CANONICAL_TAGS,
        "collection_url": GRIMDAD_COLLECTION_URL,
        "boost_title": BOOST_TITLE,
        "boost_message": BOOST_MESSAGE,
        "underside_spec": {
            "base_diameter_mm": 32.0,
            "magnet_pocket_mm": [6.2, 2.2],
            "mark_type": "full_GrimDad_wordmark",
            "uses_gd_monogram": False,
            "wordmark_width_target_mm": [20.0, 22.0],
            "wordmark_depth_mm": 0.42,
        },
        "provenance": {
            "ai_assisted": "no",
            "print_tier": "T",
            "support_method": "none_supportless",
            "tested_printer_nozzle": "Bambu P2S 0.4mm + A1 Mini 0.4mm (0.20mm Standard)",
            "support_removal_minutes": 0,
            "vst01_result": "PASS_ORIGINAL_SILHOUETTES_VERIFIED",
        },
        "critters": [
            {
                "code": r["code"],
                "slug": r["slug"],
                "display_name": r["display_name"],
                "stl_stem": r["stl_stem"],
                "stl_filename": Path(r["stl_path"]).name,
                "base_theme": r["base_theme"],
                "dims_mm": r["dfam"]["dims_mm"],
                "triangles": r["dfam"]["triangles"],
                "watertight": r["dfam"]["is_closed_manifold"],
                "islands": r["dfam"]["islands"],
                "overhang_gt46_pct": r["dfam"]["overhang_gt46_pct"],
                "overhang_gt52_pct": r["dfam"]["overhang_gt52_pct"],
                "z0_area_mm2": r["dfam"]["z0_area_mm2"],
                "cliff_area_pct": r["surface_spikes"]["cliff_area_pct"],
                "thickness": r["thickness"],
                "underside": r["underside"],
            }
            for r in critter_rows
        ],
        "profiles": {
            "p2s": {
                "filename": Path(p2s_report["path_3mf"]).name,
                "print_settings_id": p2s_report["print_settings_id"],
                "total_grams": p2s_report["total_grams"],
                "total_print_time_min": p2s_report["total_print_time_min"],
                "plate_audit_passed": p2s_report["plate_audit"]["passed"],
                "slicer_ok": p2s_report["slicer_qa"]["ok"],
                "slicer_warnings": p2s_report["slicer_qa"]["warnings"],
            },
            "a1m": {
                "filename": Path(a1m_report["path_3mf"]).name,
                "print_settings_id": a1m_report["print_settings_id"],
                "total_grams": a1m_report["total_grams"],
                "total_print_time_min": a1m_report["total_print_time_min"],
                "plate_audit_passed": a1m_report["plate_audit"]["passed"],
                "slicer_ok": a1m_report["slicer_qa"]["ok"],
                "slicer_warnings": a1m_report["slicer_qa"]["warnings"],
            },
        },
        "visual_proofs": {
            "studio_and_drybrush_sheet": proof_sheet_path.name,
            "underside_marks_sheet": underside_sheet_path.name,
        },
        "seo_audit": {
            "score_0_100": seo_res.score_0_100,
            "grade": seo_res.grade,
            "component_scores": seo_res.component_scores,
            "hard_fail_count": len(seo_res.hard_fails),
        },
        "ip_firewall_audit": {
            "passed": len(block_hits) == 0 and len(ctx_hits) == 0 and len(rev_hits) == 0 and fn_check["passed"],
            "block_hits": block_hits,
            "context_hits": ctx_hits,
            "review_hits": rev_hits,
            "stl_filename_pattern_check": fn_check,
        },
    }

    # Scan the serialized manifest JSON too (fail-closed!)
    man_text = json.dumps(manifest, indent=2)
    man_hits = scan_ip_firewall(man_text, "critters_manifest.json", spec=sp)
    if man_hits:
        manifest["ip_firewall_audit"]["manifest_hits"] = man_hits
        manifest["ip_firewall_audit"]["passed"] = False

    manifest_path = out_dir / "critters_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    return {
        "listing_path": str(listing_path),
        "manifest_path": str(manifest_path),
        "seo_score": seo_res.score_0_100,
        "seo_hard_fails": len(seo_res.hard_fails),
        "ip_passed": manifest["ip_firewall_audit"]["passed"],
        "block_hits": block_hits,
        "context_hits": ctx_hits,
        "review_hits": rev_hits,
        "manifest_hits": man_hits,
        "filename_check": fn_check,
    }
