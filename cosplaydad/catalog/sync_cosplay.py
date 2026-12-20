#!/usr/bin/env python3
"""
Sync `@CosplayDad3D` Multi-Franchise Cosplay Accessories Catalog (`MW_100`–`MW_117`)
=====================================================================================
Strictly READ-ONLY scanner for `G:\\My Drive\\!cosplaydad3d\\04_MakerWorld_Models\\MW_100*..MW_117*`
(`497` character packs across `18` franchises, `3,954` watertight 2-manifold STLs).

Cross-references `live_makerworld_links.json` (and `pipeline_state.json`, read-only) so any
published MakerWorld listing auto-links and updates status seamlessly.

Outputs compact minified JSON (< 300 KB) to:
    `c:\\P\\CosplayDad3D\\pwa_public\\cosplay_accessories_catalog.json`

Usage:
    python c:\\P\\CosplayDad3D\\scripts\\sync_cosplay_catalog.py
"""

from __future__ import annotations

import datetime as dt
import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from path_config import find_drive_root, find_workspace_root  # noqa: E402

PROFILE_URL = "https://makerworld.com/en/@CosplayDad3D"

# Canonical lightweight metadata for MW_100..MW_117 (pure-stdlib, zero heavy CAD imports)
SERIES_META: Dict[str, Dict[str, str]] = {
    "MW_100": {
        "folder": "MW_100_Genshin_Accessories",
        "franchise": "Genshin Impact",
        "short": "Genshin",
        "rights_holder": "HoYoverse",
        "ip_tier": "GREEN",
    },
    "MW_101": {
        "folder": "MW_101_Honkai_Star_Rail_Accessories",
        "franchise": "Honkai: Star Rail",
        "short": "HSR",
        "rights_holder": "HoYoverse",
        "ip_tier": "GREEN",
    },
    "MW_102": {
        "folder": "MW_102_Wuthering_Waves_Accessories",
        "franchise": "Wuthering Waves",
        "short": "WuWa",
        "rights_holder": "Kuro Games",
        "ip_tier": "GREEN",
    },
    "MW_103": {
        "folder": "MW_103_Zenless_Zone_Zero_Accessories",
        "franchise": "Zenless Zone Zero",
        "short": "ZZZ",
        "rights_holder": "HoYoverse",
        "ip_tier": "GREEN",
    },
    "MW_104": {
        "folder": "MW_104_Arknights_Endfield_Accessories",
        "franchise": "Arknights & Arknights: Endfield",
        "short": "Arknights",
        "rights_holder": "Hypergryph / Gryphline",
        "ip_tier": "GREEN",
    },
    "MW_105": {
        "folder": "MW_105_Honkai_Impact_3rd_Accessories",
        "franchise": "Honkai Impact 3rd",
        "short": "HI3",
        "rights_holder": "HoYoverse",
        "ip_tier": "GREEN",
    },
    "MW_106": {
        "folder": "MW_106_Blue_Archive_Accessories",
        "franchise": "Blue Archive",
        "short": "Blue Archive",
        "rights_holder": "Nexon / Yostar",
        "ip_tier": "GREEN",
    },
    "MW_107": {
        "folder": "MW_107_Valorant_Accessories",
        "franchise": "Valorant",
        "short": "Valorant",
        "rights_holder": "Riot Games",
        "ip_tier": "GREEN_FREE_ONLY",
    },
    "MW_108": {
        "folder": "MW_108_League_Of_Legends_Accessories",
        "franchise": "League of Legends (Game Canon)",
        "short": "LoL",
        "rights_holder": "Riot Games",
        "ip_tier": "GREEN_FREE_ONLY",
    },
    "MW_109": {
        "folder": "MW_109_Clair_Obscur_E33_Accessories",
        "franchise": "Clair Obscur: Expedition 33",
        "short": "Expedition 33",
        "rights_holder": "Sandfall Interactive",
        "ip_tier": "GREEN",
    },
    "MW_110": {
        "folder": "MW_110_NIKKE_Accessories",
        "franchise": "Goddess of Victory: NIKKE",
        "short": "NIKKE",
        "rights_holder": "Shift Up",
        "ip_tier": "GREEN",
    },
    "MW_111": {
        "folder": "MW_111_Azur_Lane_Accessories",
        "franchise": "Azur Lane (Default Naval Uniforms Only)",
        "short": "Azur Lane",
        "rights_holder": "Manjuu / Yostar",
        "ip_tier": "GREEN",
    },
    "MW_112": {
        "folder": "MW_112_Cyberpunk_Witcher_Accessories",
        "franchise": "Cyberpunk 2077 & The Witcher",
        "short": "Cyberpunk / Witcher",
        "rights_holder": "CD Projekt Red",
        "ip_tier": "PLATINUM_GREEN",
    },
    "MW_113": {
        "folder": "MW_113_Hades_Accessories",
        "franchise": "Hades & Hades II",
        "short": "Hades",
        "rights_holder": "Supergiant Games",
        "ip_tier": "GREEN",
    },
    "MW_114": {
        "folder": "MW_114_Hollow_Knight_Silksong_Accessories",
        "franchise": "Hollow Knight & Silksong",
        "short": "Hollow Knight",
        "rights_holder": "Team Cherry",
        "ip_tier": "GREEN",
    },
    "MW_115": {
        "folder": "MW_115_Limbus_Company_Accessories",
        "franchise": "Limbus Company",
        "short": "Limbus",
        "rights_holder": "Project Moon",
        "ip_tier": "GREEN",
    },
    "MW_116": {
        "folder": "MW_116_Touhou_Project_Accessories",
        "franchise": "Touhou Project",
        "short": "Touhou",
        "rights_holder": "Team Shanghai Alice / ZUN",
        "ip_tier": "PLATINUM_GREEN",
    },
    "MW_117": {
        "folder": "MW_117_Warframe_Valve_Accessories",
        "franchise": "Warframe & Valve (TF2 / Portal)",
        "short": "Warframe / Valve",
        "rights_holder": "Digital Extremes / Valve",
        "ip_tier": "GREEN",
    },
}

_SERIES_DIR_RE = re.compile(r"^(MW_(?:10[0-9]|11[0-7]))_")
_CHAR_DIR_RE = re.compile(r"^(C\d+)_")

_RE_CAMEL = re.compile(r"([a-z])([A-Z])")
_RE_SEP = re.compile(r"[_\-/\\.,()]+")

_TAG_PATTERNS: Tuple[Tuple[str, re.Pattern[str], bool], ...] = (
    ("Floating Halo", re.compile(r"\bhalos?\b"), True),
    ("Wearable Mask", re.compile(r"\b(masks?|half\s*mask|faceplate|visage|respirator)\b"), False),
    ("Open Eyewear", re.compile(r"\b(eyewear|glasses|goggles|visors?|monocles?|shades|spectacles|sunglasses)\b"), False),
    ("Eyepatch", re.compile(r"\b(eye\s*patch|eyepatch|ocular\s*patch)\b"), False),
    ("Crown / Tiara", re.compile(r"\b(crowns?|tiaras?|diadems?|circlets?|coronets?|laurels?|headpiece|hair\s*crown)\b"), False),
    (
        "Pauldron / Armor",
        re.compile(
            r"\b(pauldrons?|armou?r|bracers?|gauntlets?|greaves?|vambraces?|"
            r"shoulder\s*(?:guard|plate|piece|board|crest|capelet)|"
            r"chestplate|breastplate|cuirass|epaulettes?|epaulets?|gorget|tasset)\b"
        ),
        False,
    ),
    ("Buckle / Clasp", re.compile(r"\b(buckles?|clasps?|fasteners?|latches?|carabiners?|belt\s*clips?|cinch)\b"), False),
    ("Dovetail Wings", re.compile(r"\b(dovetails?|wings?|winglets?|pinions?)\b"), True),
)


def _norm_tokens(text: str) -> str:
    s = _RE_CAMEL.sub(r"\1 \2", text)
    return _RE_SEP.sub(" ", s).lower()


def derive_hardware_tags(pieces: List[Dict[str, Any]]) -> List[str]:
    """Derive smart hardware capability tags from piece filenames, zones, and halo/dovetail flags."""
    has_halo_flag = any(bool(p.get("is_halo")) for p in pieces)
    fz_parts: List[str] = []
    rig_parts: List[str] = []
    for p in pieces:
        fz_parts.append(f"{p.get('file', '')} {p.get('body_zone', '')}")
        rig_parts.append(str(p.get("mount_rig", "")))

    fz_norm = _norm_tokens(" | ".join(fz_parts))
    rig_norm = _norm_tokens(" | ".join(rig_parts))

    tags: List[str] = []
    for label, pattern, also_check_rig in _TAG_PATTERNS:
        if label == "Floating Halo" and has_halo_flag:
            tags.append(label)
            continue
        if pattern.search(fz_norm):
            tags.append(label)
            continue
        if also_check_rig and pattern.search(rig_norm):
            tags.append(label)
    return tags


def _dir_has_files(path: Path) -> bool:
    try:
        return path.is_dir() and any(path.iterdir())
    except OSError:
        return False


def _load_live_links(drive_root: Path, ws_root: Path) -> Dict[str, str]:
    """Read-only lookup map from live_makerworld_links.json & pipeline_state.json."""
    url_map: Dict[str, str] = {}

    link_candidates = [
        drive_root / "08_Instagram_Advertising_And_MakerWorld_Funnel" / "live_makerworld_links.json",
        drive_root / "04_MakerWorld_Models" / "live_makerworld_links.json",
        drive_root / "live_makerworld_links.json",
        ws_root / "live_makerworld_links.json",
    ]
    for lp in link_candidates:
        if not lp.is_file():
            continue
        try:
            raw = json.loads(lp.read_text(encoding="utf-8"))
        except Exception:
            continue
        models_obj = raw.get("models") if isinstance(raw, dict) else None
        if isinstance(models_obj, dict):
            for key, info in models_obj.items():
                if isinstance(info, str) and info.startswith("http"):
                    url_map[key.strip().lower()] = info.strip()
                elif isinstance(info, dict):
                    url = str(info.get("url") or info.get("makerworld_url") or "").strip()
                    if url.startswith("http"):
                        url_map[key.strip().lower()] = url
                        for alias_k in ("short_id", "project_id", "rel_path", "folder"):
                            av = str(info.get(alias_k) or "").strip()
                            if av:
                                url_map[av.lower()] = url

    # Also cross-check pipeline_state.json strictly READ-ONLY
    state_path = drive_root / "pipeline_state.json"
    if state_path.is_file():
        try:
            st = json.loads(state_path.read_text(encoding="utf-8"))
            for key, entry in (st.get("models") or {}).items():
                if not isinstance(entry, dict):
                    continue
                url = str(entry.get("makerworld_url") or "").strip()
                if entry.get("published_mw") and url.startswith("http"):
                    url_map.setdefault(key.strip().lower(), url)
        except Exception:
            pass

    return url_map


def _lookup_live_url(
    url_map: Dict[str, str],
    series: str,
    code: str,
    series_folder: str,
    char_folder: str,
    project_id: str,
) -> str:
    compact_series = series.replace("_", "")
    candidates = (
        f"{series_folder}/{char_folder}",
        f"{series}-{code}",
        f"{series}_{code}",
        f"{compact_series}-{code}",
        f"{compact_series}_{code}",
        project_id,
        char_folder,
    )
    for key in candidates:
        if not key:
            continue
        url = url_map.get(key.lower())
        if url:
            return url
    return ""


def scan_cosplay_accessories(
    drive_root: Optional[Path] = None,
    ws_root: Optional[Path] = None,
) -> Dict[str, Any]:
    """
    Strictly READ-ONLY scan of `MW_100`–`MW_117` under `04_MakerWorld_Models/`.
    Returns full structured catalog dict ready for minified export or API response.
    """
    d_root = Path(drive_root) if drive_root is not None else find_drive_root()
    w_root = Path(ws_root) if ws_root is not None else find_workspace_root()
    mw_root = d_root / "04_MakerWorld_Models"

    url_map = _load_live_links(d_root, w_root)

    packs: List[Dict[str, Any]] = []
    franchises_out: List[Dict[str, Any]] = []
    status_counts = {"built": 0, "primed": 0, "ready": 0, "published": 0}

    tot_stls = 0
    tot_heroes = 0
    tot_curved = 0
    tot_pcs = 0
    tot_plates = 0
    tot_pla = 0.0
    tot_flagged = 0

    if not mw_root.is_dir():
        raise FileNotFoundError(f"04_MakerWorld_Models directory not found at {mw_root}")

    series_dirs: List[Tuple[str, Path]] = []
    for entry in sorted(mw_root.iterdir(), key=lambda p: p.name):
        if not entry.is_dir():
            continue
        m_s = _SERIES_DIR_RE.match(entry.name)
        if m_s:
            series_dirs.append((m_s.group(1), entry))

    for series_code, s_dir in series_dirs:
        meta = SERIES_META.get(series_code, {})
        char_dirs = sorted(
            (d for d in s_dir.iterdir() if d.is_dir() and _CHAR_DIR_RE.match(d.name)),
            key=lambda p: p.name,
        )
        if not char_dirs:
            continue

        f_count = 0
        f_stls = 0
        f_heroes = 0
        f_curved = 0
        f_pcs = 0
        f_plates = 0
        f_pla = 0.0
        f_status = {"built": 0, "primed": 0, "ready": 0, "published": 0}
        f_franchise = meta.get("franchise") or s_dir.name
        f_rights = meta.get("rights_holder") or ""
        f_ip_tier = meta.get("ip_tier") or "GREEN"
        f_short = meta.get("short") or series_code

        for c_dir in char_dirs:
            man_path = c_dir / "ACCESSORY_MANIFEST.json"
            if not man_path.is_file():
                continue
            try:
                man = json.loads(man_path.read_text(encoding="utf-8"))
            except Exception:
                continue

            pieces = man.get("pieces") or []
            code_match = _CHAR_DIR_RE.match(c_dir.name)
            code = str(man.get("code") or (code_match.group(1) if code_match else c_dir.name[:4]))
            project_id = str(man.get("project_id") or f"{series_code}-{code}")
            franchise = str(man.get("game") or f_franchise)
            rights_holder = str(man.get("rights_holder") or f_rights)
            ip_tier = str(man.get("ip_tier") or f_ip_tier)
            character = str(man.get("character") or c_dir.name.replace("_", " "))

            # Sync series-level labels from first valid manifest if missing in SERIES_META
            if not f_rights and rights_holder:
                f_rights = rights_holder

            stls = int(man.get("total_unique_stls", len(pieces)))
            heroes = sum(
                1 for p in pieces
                if p.get("mw99_bespoke_hero") or str(p.get("id", "")).upper().startswith("H")
            )
            curved_list = man.get("curved_hero_parts_mw99_style")
            curved = (
                len(curved_list)
                if isinstance(curved_list, list)
                else sum(1 for p in pieces if p.get("curved_mw99_style"))
            )
            pcs = int(man.get("total_printed_pieces") or sum(int(p.get("print_qty", 1)) for p in pieces))
            pla_g = round(float(man.get("total_full_costume_pla_g") or 0.0), 1)
            b3 = man.get("bambu_3mf_profile") or {}
            plates = int(b3.get("plate_count") or len(b3.get("plates") or []))
            flagged = len(man.get("flagged_complex_for_manual_sculpt") or [])

            live_url = _lookup_live_url(
                url_map=url_map,
                series=series_code,
                code=code,
                series_folder=s_dir.name,
                char_folder=c_dir.name,
                project_id=project_id,
            )
            if live_url:
                status = "published"
            elif _dir_has_files(c_dir / "MakerWorld_Ready"):
                status = "ready"
            elif _dir_has_files(c_dir / "MakerWorld_Primed"):
                status = "primed"
            else:
                status = "built"

            tags = derive_hardware_tags(pieces)
            rel_path = f"{s_dir.name}/{c_dir.name}"

            pack_rec: Dict[str, Any] = {
                "series": series_code,
                "franchise": franchise,
                "rights_holder": rights_holder,
                "ip_tier": ip_tier,
                "code": code,
                "folder": c_dir.name,
                "character": character,
                "stls": stls,
                "heroes": heroes,
                "curved": curved,
                "pcs": pcs,
                "pla_g": pla_g,
                "plates": plates,
                "flagged": flagged,
                "status": status,
                "tags": tags,
                "rel_path": rel_path,
            }
            if live_url:
                pack_rec["url"] = live_url

            packs.append(pack_rec)

            f_count += 1
            f_stls += stls
            f_heroes += heroes
            f_curved += curved
            f_pcs += pcs
            f_plates += plates
            f_pla += pla_g
            f_status[status] += 1

            status_counts[status] += 1
            tot_stls += stls
            tot_heroes += heroes
            tot_curved += curved
            tot_pcs += pcs
            tot_plates += plates
            tot_pla += pla_g
            tot_flagged += flagged

        franchises_out.append(
            {
                "series": series_code,
                "folder": s_dir.name,
                "franchise": f_franchise,
                "short": f_short,
                "rights_holder": f_rights,
                "ip_tier": f_ip_tier,
                "count": f_count,
                "stls": f_stls,
                "heroes": f_heroes,
                "curved": f_curved,
                "pcs": f_pcs,
                "plates": f_plates,
                "pla_g": round(f_pla, 1),
                "built": f_status["built"],
                "primed": f_status["primed"],
                "ready": f_status["ready"],
                "published": f_status["published"],
            }
        )

    return {
        "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "profile_url": PROFILE_URL,
        "summary": {
            "franchises": len(franchises_out),
            "characters": len(packs),
            "stls": tot_stls,
            "heroes": tot_heroes,
            "curved": tot_curved,
            "pcs": tot_pcs,
            "plates": tot_plates,
            "pla_g": round(tot_pla, 1),
            "flagged": tot_flagged,
            "status_counts": status_counts,
        },
        "franchises": franchises_out,
        "packs": packs,
    }


def default_cosplay_catalog_path(ws_root: Optional[Path] = None) -> Path:
    """Private local cache path (NEVER inside `pwa_public/` — accessories are Nora/VelvetCaliper paid Cults3D!)."""
    root = Path(ws_root) if ws_root is not None else find_workspace_root()
    return root / ".local_cache" / "velvetcaliper_accessories_catalog.json"


def write_cosplay_catalog(out_path: Optional[Path] = None) -> Tuple[Path, Dict[str, Any], int]:
    """Scan Drive strictly read-only and write compact minified JSON into private local cache (NEVER `pwa_public/`)."""
    ws_root = find_workspace_root()
    target = Path(out_path) if out_path is not None else default_cosplay_catalog_path(ws_root)

    # Safety guard: NEVER write to Google Drive!
    drive_root = find_drive_root().resolve()
    target_res = target.resolve()
    if drive_root in target_res.parents or target_res == drive_root:
        raise PermissionError(f"Refusing to write inside Google Drive: {target_res}")

    catalog = scan_cosplay_accessories(drive_root=drive_root, ws_root=ws_root)
    payload = json.dumps(catalog, ensure_ascii=False, separators=(",", ":"))
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(payload, encoding="utf-8")
    size_bytes = target.stat().st_size
    return target, catalog, size_bytes


def main() -> int:
    out_path, catalog, size_bytes = write_cosplay_catalog()
    s = catalog["summary"]
    kb = size_bytes / 1024.0
    print(f"[Cosplay Catalog Sync] Wrote {out_path} ({size_bytes:,} bytes / {kb:.1f} KB)")
    print(
        f"  Franchises: {s['franchises']} | Characters: {s['characters']} | "
        f"STLs: {s['stls']:,} | Heroes: {s['heroes']:,} | Curved: {s['curved']:,} | "
        f"Pieces: {s['pcs']:,} | Plates: {s['plates']:,} | PLA: {s['pla_g']/1000.0:.2f} kg"
    )
    print(f"  Status breakdown: {s['status_counts']}")
    if size_bytes >= 300 * 1024:
        print(f"  [WARN] Catalog size {kb:.1f} KB exceeds 300 KB budget!", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
