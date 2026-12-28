#!/usr/bin/env python3
"""
EmberStage Studio Rig -> CosplayDad3D Curated Ingest & Polish Pipeline
======================================================================
Bridges flat `01_Inbox_Drop/` captures + `_manifests/*.json` (and legacy `Studio_*`
subfolders) from `C:\\P\\Lighting` directly into `04_MakerWorld_Models/` (or Suites).

Key Design Rules:
- Hard Handoff at `01_Inbox_Drop/`: `Lighting` handles optical capture only;
  `CosplayDad3D` curates the top 4-5 diverse angles/lighting looks, tags `_HERO_`,
  smart-tightens framing on compact props (ornaments/miniatures), cleans velvet lint,
  routes matched 4:3 (`2400x1800`) + 4:5 (`1440x1800`) sets + 360° spin MP4s,
  and deletes unpicked strobe clutter from `01_Inbox_Drop/`.
- Supports BOTH current paired files (`*_4x3_MW.jpg` + `*_4x5_IG.jpg`) AND streamlined
  single high-res master stills (`shot01_HERO_0deg_..._master.jpg`).
"""

from __future__ import annotations

import argparse
import datetime
import difflib
import json
import re
import shutil
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np
from PIL import Image, ImageEnhance, ImageFilter, ImageOps

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from path_config import find_drive_root

DRIVE_ROOT = find_drive_root()
INBOX_DIR = DRIVE_ROOT / "01_Inbox_Drop"
MANIFESTS_DIR = INBOX_DIR / "_manifests"
CULLED_INBOX_DIR = INBOX_DIR / "_culled"
MW_MODELS_DIR = DRIVE_ROOT / "04_MakerWorld_Models"
PARAMETRIC_DIR = DRIVE_ROOT / "06_Parametric_Suites"
TABLETOP_DIR = DRIVE_ROOT / "07_Universal_Tabletop_Base_And_Tray_Suite"
EMBERSTAGE_DIR = DRIVE_ROOT / "09_EmberStage_Studio_Lighting_Rig"
READY_DIR = DRIVE_ROOT / "02_Ready_To_Post"
STUDIO_BACKUP_DIR = DRIVE_ROOT / "99_Raw_Originals_Backup" / "Studio_Captures"
SUPERSEDED_PHOTOS_DIR = DRIVE_ROOT / "99_Raw_Originals_Backup" / "_Superseded_Photos"


PIPELINE_STATE_PATH = DRIVE_ROOT / "pipeline_state.json"

CAD_RENDER_FILENAME_RE = re.compile(
    r"(matcap|clay_render|4view|verify|mw_story|multicolor_render|visor_concept|"
    r"how_it_works|engineered_kit_sheet|wearable_fit_and_straps|cleanup_closeups|"
    r"bambustudio_native_render|_preview\.|demo_snowflakes_sheet|1to1_visor_template|"
    r"ribsplit_exploded|before_vs_|modular_exploded_|modular_exposedback_|"
    r"modular_base_and_assembled_check|2plate_layout|"
    r"_hero_bespoke_|_plates_bambu_|_group_clay_|_detail_sheet_|"
    r"06_cad_|07_cad_|08_cad_|09_cad_|09_bambu_|"
    r"complete_catalog_proof|group_hero_clay|curved_mannequin_fit|"
    r"bambu_3mf_plates|bespoke_heroes|_proof\.)",
    re.IGNORECASE,
)

COSPLAY_SERIES_DIR_RE = re.compile(r"^MW_(1(?:0[0-9]|1[0-7]))(?:_(.+))?$", re.IGNORECASE)
COSPLAY_CHAR_DIR_RE = re.compile(r"^(C\d{3})(?:_(.+))?$", re.IGNORECASE)
COSPLAY_PACK_PAIR_RE = re.compile(
    r"(?:^|[^a-z0-9])mw_?(1\d{2})[\s_\-/\\]*c(\d{1,3})(?=$|[^a-z0-9]|_)",
    re.IGNORECASE,
)
COSPLAY_PACK_PATH_RE = re.compile(
    r"(?:^|[^a-z0-9])mw_?(1\d{2})[^/\\]*[/\\]c(\d{1,3})(?=$|[^a-z0-9]|_)",
    re.IGNORECASE,
)
LEGACY_MW_CODE_RE = re.compile(
    r"(?:^|[^a-z0-9])mw_?(\d{2}[a-z]*)(?=$|[^a-z0-9]|_)",
    re.IGNORECASE,
)


def is_true_real_print_photo(filename: str) -> bool:
    """Return True only for genuine camera / EmberStage photos of physical 3D prints (excludes Blender/CAD verification renders)."""
    return not bool(CAD_RENDER_FILENAME_RE.search(filename))


def _load_completed_ids() -> set[str]:
    """Return model IDs marked `completed`, `published_mw`, or `shelved` in `pipeline_state.json`."""
    done: set[str] = set()
    if PIPELINE_STATE_PATH.is_file():
        try:
            st = json.loads(PIPELINE_STATE_PATH.read_text(encoding="utf-8")).get("models", {})
            for mid, info in st.items():
                if isinstance(info, dict) and (
                    info.get("completed")
                    or info.get("published_mw")
                    or info.get("shelved")
                    or str(info.get("publish_status") or "").strip().upper() in ("SHELVED", "PERSONAL", "PRIVATE")
                ):
                    done.add(mid)
        except Exception:
            pass
    return done


def _is_cosplay_series_container(d: Path) -> bool:
    """Return True for MW_100–MW_117 franchise containers (or future MW_1XX dirs holding C###_* packs)."""
    if COSPLAY_SERIES_DIR_RE.match(d.name):
        return True
    m_hi = re.match(r"^MW_(\d{3})(?:_|$)", d.name, re.IGNORECASE)
    if m_hi and int(m_hi.group(1)) >= 100:
        try:
            return any(c.is_dir() and COSPLAY_CHAR_DIR_RE.match(c.name) for c in d.iterdir())
        except OSError:
            return False
    return False


def _extract_cosplay_pack_id(text: str) -> Optional[str]:
    """Normalize aliases like MW_106-C001, MW106_C001, MW_106/C001, or MW_106_*/C001_* -> 'MW_106-C001'."""
    if not text:
        return None
    m = COSPLAY_PACK_PAIR_RE.search(text) or COSPLAY_PACK_PATH_RE.search(text)
    if not m:
        return None
    series_num = int(m.group(1))
    char_num = int(m.group(2))
    return f"MW_{series_num}-C{char_num:03d}"


def _normalize_slug_token(text: str) -> str:
    s = re.sub(r"[\s\-]+", "_", text.strip().lower())
    s = re.sub(r"_accessories$", "", s)
    return s.strip("_")


def _clean_session_key_for_matching(session_key: str) -> str:
    """Strip extension, timestamp/Studio prefixes, and EmberStage shot/angle suffixes."""
    stem = Path(session_key).stem if "." in session_key else session_key
    s = re.sub(r"^\d{8}_\d{6}_", "", stem)
    s = re.sub(r"^studio_(?:\d{8}(?:_\d{6})?_)?", "", s, flags=re.IGNORECASE)
    s = re.sub(r"_(?:shot|pick)\d+.*$", "", s, flags=re.IGNORECASE)
    s = re.sub(r"_(?:hero|tile\d+|\d+deg|4x3_mw|4x5_ig|master).*$", "", s, flags=re.IGNORECASE)
    return s.strip(" _-")


def list_all_project_targets(
    include_completed: bool = False,
    include_cosplay_packs: bool = False,
) -> List[Dict[str, object]]:
    """Collect valid MakerWorld, Cosplay Pack, & Parametric targets for Pi 5 Start Screen and ingest routing."""
    targets: List[Dict[str, object]] = []
    img_exts = {".jpg", ".jpeg", ".png", ".webp"}
    completed_ids = set() if include_completed else _load_completed_ids()

    if MW_MODELS_DIR.exists():
        for d in sorted(MW_MODELS_DIR.iterdir()):
            if not (d.is_dir() and d.name.startswith("MW_")):
                continue

            if _is_cosplay_series_container(d):
                if not include_cosplay_packs:
                    continue
                m_series = re.match(r"^MW_(\d+)(?:_(.+))?$", d.name, re.IGNORECASE)
                if not m_series:
                    continue
                series_code = f"MW_{m_series.group(1)}"
                raw_series_label = re.sub(r"_accessories$", "", m_series.group(2) or "", flags=re.IGNORECASE)
                series_label = raw_series_label.replace("_", " ").strip()
                for c in sorted(d.iterdir()):
                    if not c.is_dir():
                        continue
                    m_char = COSPLAY_CHAR_DIR_RE.match(c.name)
                    if not m_char:
                        continue
                    char_code = m_char.group(1).upper()
                    pack_id = f"{series_code}-{char_code}"
                    rel_pair = f"{d.name}/{c.name}"
                    if pack_id in completed_ids or rel_pair in completed_ids:
                        continue
                    char_slug = re.sub(r"_accessories$", "", m_char.group(2) or "", flags=re.IGNORECASE).strip("_")
                    char_label = char_slug.replace("_", " ").strip() or char_code
                    title = f"{char_label} ({series_label})" if series_label else char_label

                    stl_dir = c / "05_Final_STL_Under500k"
                    bambu_dir = c / "06_Bambu_3MF_Profile"
                    stl_count = len(list(stl_dir.glob("*.stl"))) if stl_dir.is_dir() else 0
                    if stl_count == 0 and bambu_dir.is_dir():
                        stl_count = len(list(bambu_dir.glob("*.3mf")))

                    rp_dir = c / "07_Real_Print_Photos"
                    real_photos = []
                    has_emberstage_shot = False
                    if rp_dir.is_dir():
                        for p in rp_dir.iterdir():
                            if p.is_file() and p.suffix.lower() in img_exts:
                                if "emberstage" in p.name.lower():
                                    has_emberstage_shot = True
                                if is_true_real_print_photo(p.name):
                                    real_photos.append(p)

                    targets.append(
                        {
                            "id": pack_id,
                            "code": pack_id,
                            "series_code": series_code,
                            "char_code": char_code,
                            "char_slug": char_slug,
                            "title": title,
                            "group": "Cosplay Accessories",
                            "rel_path": f"04_MakerWorld_Models/{d.name}/{c.name}",
                            "photos_rel": f"04_MakerWorld_Models/{d.name}/{c.name}/07_Real_Print_Photos",
                            "stl_ready": stl_count > 0,
                            "stl_count": stl_count,
                            "real_photo_count": len(real_photos),
                            "shot_on_emberstage": has_emberstage_shot,
                            "needs_shoot": (stl_count > 0) and (not has_emberstage_shot),
                            "is_cosplay_pack": True,
                            "primed": (c / "MakerWorld_Primed").is_dir(),
                            "ready": (c / "MakerWorld_Ready").is_dir(),
                        }
                    )
                continue

            if d.name in completed_ids:
                continue
            parts = d.name.split("_", 2)
            code = f"{parts[0]}_{parts[1]}" if len(parts) >= 2 else d.name
            label = parts[2].replace("_", " ") if len(parts) >= 3 else d.name
            stl_dir = d / "05_Final_STL_Under500k"
            bambu_dir = d / "06_Bambu_3MF_Profile"
            stl_count = len(list(stl_dir.glob("*.stl"))) if stl_dir.exists() else 0
            if stl_count == 0 and bambu_dir.exists():
                stl_count = len(list(bambu_dir.glob("*.3mf")))
            rp_dir = d / "07_Real_Print_Photos"
            real_photos = []
            has_emberstage_shot = False
            if rp_dir.exists():
                for p in rp_dir.iterdir():
                    if p.is_file() and p.suffix.lower() in img_exts:
                        if "emberstage" in p.name.lower():
                            has_emberstage_shot = True
                        if is_true_real_print_photo(p.name):
                            real_photos.append(p)
            targets.append(
                {
                    "id": d.name,
                    "code": code,
                    "title": label,
                    "group": "MakerWorld Models",
                    "rel_path": f"04_MakerWorld_Models/{d.name}",
                    "photos_rel": f"04_MakerWorld_Models/{d.name}/07_Real_Print_Photos",
                    "stl_ready": stl_count > 0,
                    "stl_count": stl_count,
                    "real_photo_count": len(real_photos),
                    "shot_on_emberstage": has_emberstage_shot,
                    "needs_shoot": (stl_count > 0) and (not has_emberstage_shot),
                    "is_cosplay_pack": False,
                }
            )

    if TABLETOP_DIR.exists():
        for d in sorted(TABLETOP_DIR.iterdir()):
            if d.is_dir() and re.match(r"^\d{2}_", d.name) and not d.name.startswith("00_"):
                tid = f"Tabletop_{d.name}"
                if tid in completed_ids:
                    continue
                rp_dir = d / "Real_Print_Photos"
                has_es = rp_dir.exists() and any("emberstage" in p.name.lower() for p in rp_dir.iterdir() if p.is_file())
                targets.append(
                    {
                        "id": tid,
                        "code": f"TT_{d.name[:2]}",
                        "title": d.name[3:].replace("_", " "),
                        "group": "Tabletop Suite",
                        "rel_path": f"07_Universal_Tabletop_Base_And_Tray_Suite/{d.name}",
                        "photos_rel": f"07_Universal_Tabletop_Base_And_Tray_Suite/{d.name}/Real_Print_Photos",
                        "stl_ready": True,
                        "stl_count": len(list(d.rglob("*.stl"))) + len(list(d.rglob("*.scad"))),
                        "real_photo_count": 1,
                        "shot_on_emberstage": has_es,
                        "needs_shoot": not has_es,
                        "is_cosplay_pack": False,
                    }
                )

    if EMBERSTAGE_DIR.exists() and "EmberStage_Rig" not in completed_ids:
        targets.append(
            {
                "id": "EmberStage_Rig",
                "code": "RIG_09",
                "title": "EmberStage Studio Lighting Rig",
                "group": "Studio Hardware",
                "rel_path": "09_EmberStage_Studio_Lighting_Rig",
                "photos_rel": "09_EmberStage_Studio_Lighting_Rig/02_CAD_Renders_And_Diagrams",
                "stl_ready": True,
                "stl_count": len(list((EMBERSTAGE_DIR / "01_Printable_STLs").rglob("*.stl"))) if (EMBERSTAGE_DIR / "01_Printable_STLs").exists() else 4,
                "real_photo_count": 1,
                "shot_on_emberstage": False,
                "needs_shoot": True,
                "is_cosplay_pack": False,
            }
        )
    return targets


def export_pi_model_catalog(include_cosplay_packs: str = "none") -> Optional[Path]:
    """Write `cosplaydad_models.json` into 09_EmberStage_Studio_Lighting_Rig for Pi 5 dropdown sync."""
    pi_data_dir = EMBERSTAGE_DIR / "04_Pi5_Studio_Server_And_PWA_Data"
    if not EMBERSTAGE_DIR.exists():
        return None
    if isinstance(include_cosplay_packs, bool):
        mode = "all" if include_cosplay_packs else "none"
    else:
        mode = str(include_cosplay_packs or "none").strip().lower()
    if mode not in {"none", "primed", "all"}:
        raise ValueError(f"Invalid include_cosplay_packs mode '{include_cosplay_packs}'; expected 'none', 'primed', or 'all'.")

    pi_data_dir.mkdir(parents=True, exist_ok=True)
    if mode == "none":
        targets = list_all_project_targets(include_completed=False, include_cosplay_packs=False)
    else:
        all_targets = list_all_project_targets(include_completed=False, include_cosplay_packs=True)
        if mode == "primed":
            targets = [t for t in all_targets if (not t.get("is_cosplay_pack")) or bool(t.get("primed"))]
        else:
            targets = all_targets
    out_path = pi_data_dir / "cosplaydad_models.json"
    payload = {
        "updated_at": datetime.datetime.now().isoformat(timespec="seconds"),
        "count": len(targets),
        "cosplay_packs_mode": mode,
        "models": targets,
    }
    out_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return out_path


def resolve_target(
    target_query: str,
    targets: Optional[List[Dict[str, object]]] = None,
) -> Optional[Dict[str, object]]:
    """
    Resolve a legacy model, suite, or nested cosplay pack from ID, code, alias, relative path,
    or unambiguous character slug (e.g. 'MW_19', 'MW_106-C001', 'MW106_C001', 'MW_106/C001',
    'MW_106_Blue_Archive_Accessories/C001_Shiroko_Accessories', 'shiroko').
    """
    q = str(target_query or "").strip()
    if not q:
        return None
    if targets is None:
        targets = list_all_project_targets(include_completed=True, include_cosplay_packs=True)

    q_low = q.lower()
    q_slash = q_low.replace("\\", "/").strip("/")
    q_norm = re.sub(r"[\s_\-/\\]+", "", q_low)

    by_id = {str(t["id"]).lower(): t for t in targets}
    if q_low in by_id:
        return by_id[q_low]

    # Exact rel_path or trailing "<series_dir>/<char_dir>" path match
    for t in targets:
        rel_low = str(t.get("rel_path") or "").lower().replace("\\", "/").strip("/")
        if rel_low and (rel_low == q_slash or rel_low.endswith("/" + q_slash)):
            return t

    # Explicit cosplay pack alias (MW_106-C001, MW106-C001, MW_106_C001, MW_106/C001, MW_106_*/C001_*)
    pack_id = _extract_cosplay_pack_id(q)
    if pack_id and pack_id.lower() in by_id:
        return by_id[pack_id.lower()]

    # Exact code match (e.g. MW_19, MW19, MW_60A, TT_01, RIG_09)
    for t in targets:
        tcode = str(t["code"]).lower()
        if tcode == q_low or tcode.replace("_", "") == q_norm:
            return t

    # Boundary-safe prefix match on ID (guards MW_10 from matching MW_100-C001)
    prefix_matches: List[Dict[str, object]] = []
    for t in targets:
        tid = str(t["id"]).lower()
        if tid.startswith(q_low):
            next_ch = tid[len(q_low) : len(q_low) + 1]
            if q_low[-1].isdigit() and next_ch.isdigit():
                continue
            prefix_matches.append(t)
    if len(prefix_matches) == 1:
        return prefix_matches[0]
    if prefix_matches:
        non_cosplay = [t for t in prefix_matches if not t.get("is_cosplay_pack")]
        if len(non_cosplay) == 1:
            return non_cosplay[0]

    # Unambiguous cosplay character slug match (e.g. "shiroko", "castorice")
    q_slug = _normalize_slug_token(q)
    if q_slug:
        cosplay_targets = [t for t in targets if t.get("is_cosplay_pack")]
        exact_slug = [
            t for t in cosplay_targets if _normalize_slug_token(str(t.get("char_slug") or "")) == q_slug
        ]
        if len(exact_slug) == 1:
            return exact_slug[0]
        if len(exact_slug) > 1:
            return None

        if len(q_slug) >= 4:
            token_matches = [
                t
                for t in cosplay_targets
                if q_slug in _normalize_slug_token(str(t.get("char_slug") or "")).split("_")
            ]
            if len(token_matches) == 1:
                return token_matches[0]

    return None


def suggest_target_for_manifest(
    manifest: Dict,
    session_key: str,
    targets: Optional[List[Dict[str, object]]] = None,
) -> Optional[Dict[str, object]]:
    """Match explicit `model_id` first, then cosplay/legacy code badge, then unambiguous slug / fuzzy `subject_tag`."""
    if targets is None:
        targets = list_all_project_targets(include_completed=True, include_cosplay_packs=True)
    by_id = {str(t["id"]).lower(): t for t in targets}

    explicit_id = str(manifest.get("model_id") or "").strip()
    if explicit_id:
        hit = resolve_target(explicit_id, targets=targets)
        if hit is not None:
            return hit

    subject_tag = str(manifest.get("subject_tag") or "").strip()
    combined = f"{explicit_id} {session_key} {subject_tag}"

    # 1. Explicit nested cosplay pack ID anywhere in manifest/filename (e.g. MW_106-C001, MW106_C001)
    pack_id = _extract_cosplay_pack_id(combined)
    if pack_id and pack_id.lower() in by_id:
        return by_id[pack_id.lower()]

    # 2. Legacy 2-digit MW code badge (e.g. MW19, MW_60A)
    m_code = LEGACY_MW_CODE_RE.search(combined.lower())
    if m_code:
        num = m_code.group(1)
        matches = [
            t
            for t in targets
            if not t.get("is_cosplay_pack")
            and (str(t["id"]).lower().startswith(f"mw_{num}_") or str(t["code"]).lower() == f"mw_{num}")
        ]
        if len(matches) == 1:
            return matches[0]

    # 3. Direct unambiguous resolution on subject_tag or cleaned session_key (e.g. "Shiroko")
    if subject_tag:
        hit = resolve_target(subject_tag, targets=targets)
        if hit is not None:
            return hit
    cleaned_key = _clean_session_key_for_matching(session_key)
    if cleaned_key:
        hit = resolve_target(cleaned_key, targets=targets)
        if hit is not None:
            return hit

    # 4. Fuzzy match on subject_tag / cleaned session_key
    raw_tag = subject_tag or cleaned_key or session_key
    tag = re.sub(r"[_-]+", " ", raw_tag.lower()).strip()
    if not tag:
        return None
    best_score = 0.0
    second_score = 0.0
    best_target = None
    for t in targets:
        cand = f"{t['code']} {t['title']}".lower()
        score = difflib.SequenceMatcher(None, tag, cand).ratio()
        char_slug_sp = str(t.get("char_slug") or "").lower().replace("_", " ").strip()
        if char_slug_sp:
            score = max(score, difflib.SequenceMatcher(None, tag, char_slug_sp).ratio())
        for word in tag.split():
            if len(word) >= 4 and (word in cand or (char_slug_sp and word in char_slug_sp)):
                score += 0.28
        if score > best_score:
            second_score = best_score
            best_score = score
            best_target = t
        elif score > second_score:
            second_score = score

    if best_score < 0.45:
        return None
    if best_target and best_target.get("is_cosplay_pack") and (best_score - second_score) < 1e-6:
        return None
    return best_target


def despeckle_dark_velvet(im: Image.Image, luma_ceiling: float = 48.0, spike_delta: float = 11.5) -> Image.Image:
    """
    Remove isolated bright lint/dust specks on dark velvet cloth using a 9x9 MedianFilter
    + continuous shadow-mask blend, preserving 100% of the 3D print and rim-light halos.
    """
    rgb = im.convert("RGB")
    arr = np.asarray(rgb, dtype=np.float32)
    median_im = rgb.filter(ImageFilter.MedianFilter(size=9))
    med = np.asarray(median_im, dtype=np.float32)

    luma = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]
    med_luma = 0.299 * med[:, :, 0] + 0.587 * med[:, :, 1] + 0.114 * med[:, :, 2]

    speck_mask = (med_luma < luma_ceiling) & ((luma - med_luma) > spike_delta)
    cleaned = np.where(speck_mask[:, :, None], med, arr)

    clean_luma = 0.299 * cleaned[:, :, 0] + 0.587 * cleaned[:, :, 1] + 0.114 * cleaned[:, :, 2]
    toe_scale = np.clip((clean_luma - 3.5) / np.maximum(clean_luma, 1e-4), 0.30, 1.0)
    deep_shadow = clean_luma < 11.0
    cleaned = np.where(deep_shadow[:, :, None], cleaned * toe_scale[:, :, None], cleaned)

    return Image.fromarray(np.clip(cleaned, 0, 255).astype(np.uint8))


def compute_subject_bbox_and_quality(im_path: Path) -> Dict[str, object]:
    """Measure subject sharpness, brightness, and bounding box inside an EmberStage frame."""
    with Image.open(im_path) as raw:
        im = ImageOps.exif_transpose(raw).convert("RGB")
    arr = np.asarray(im, dtype=np.float32)
    h, w, _ = arr.shape
    luma = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]

    # Central window to ignore any faint outer corner vignette
    y0, y1 = int(h * 0.08), int(h * 0.92)
    x0, x1 = int(w * 0.12), int(w * 0.88)
    sub = luma[y0:y1, x0:x1]
    p99 = float(np.percentile(sub, 99))
    p50 = float(np.percentile(sub, 50))
    thresh = max(36.0, p50 + (p99 - p50) * 0.28)
    mask = sub > thresh

    if np.count_nonzero(mask) > 150:
        ys, xs = np.nonzero(mask)
        bx0 = (x0 + int(np.percentile(xs, 2))) / w
        bx1 = (x0 + int(np.percentile(xs, 98))) / w
        by0 = (y0 + int(np.percentile(ys, 2))) / h
        by1 = (y0 + int(np.percentile(ys, 98))) / h
        subj_luma = float(np.mean(sub[mask]))
    else:
        bx0, by0, bx1, by1 = 0.32, 0.25, 0.68, 0.75
        subj_luma = float(np.mean(sub))

    # Fast 2D gradient / Laplacian proxy for sharpness inside subject box
    sx0, sx1 = max(0, int(bx0 * w)), min(w, int(bx1 * w) + 1)
    sy0, sy1 = max(0, int(by0 * h)), min(h, int(by1 * h) + 1)
    patch = luma[sy0:sy1, sx0:sx1]
    if patch.shape[0] > 8 and patch.shape[1] > 8:
        lap = (
            -4.0 * patch[1:-1, 1:-1]
            + patch[:-2, 1:-1]
            + patch[2:, 1:-1]
            + patch[1:-1, :-2]
            + patch[1:-1, 2:]
        )
        sharpness = float(np.percentile(np.abs(lap), 98))
    else:
        sharpness = 0.0

    clip_pct = float(np.mean(sub >= 250.0) * 100.0)
    # Composite quality score: rewards crisp detail + healthy midtone brightness, penalizes dark/clipped
    exposure_bonus = min(subj_luma, 95.0) * 2.2 if subj_luma >= 42.0 else subj_luma * 1.1
    score = sharpness + exposure_bonus - clip_pct * 35.0
    return {
        "width": w,
        "height": h,
        "sharpness": round(sharpness, 1),
        "subj_luma": round(subj_luma, 1),
        "p99": round(p99, 1),
        "clip_pct": round(clip_pct, 2),
        "bbox": (bx0, by0, bx1, by1),
        "fill_h": round(by1 - by0, 3),
        "score": round(score, 1),
    }


def smart_frame_and_polish(
    src_path: Path,
    target_w: int,
    target_h: int,
    min_fill_h: float = 0.54,
    vertical_bias: float = 0.52,
    velvet_cleanup: bool = True,
) -> Image.Image:
    """
    Clean dark-velvet dust and smart-zoom compact subjects (like ornaments) so they
    fill `min_fill_h` of frame height without ever clipping top hooks or bottom tips.
    """
    with Image.open(src_path) as raw:
        im = ImageOps.exif_transpose(raw).convert("RGB")

    if velvet_cleanup:
        im = despeckle_dark_velvet(im)

    metrics = compute_subject_bbox_and_quality(src_path)
    bx0, by0, bx1, by1 = metrics["bbox"]
    w, h = im.size
    cx = (bx0 + bx1) * 0.5 * w
    cy = (by0 + by1) * 0.5 * h
    subj_h = max(0.12, by1 - by0) * h
    subj_w = max(0.12, bx1 - bx0) * w

    target_ratio = target_w / target_h
    # Desired crop height so subject occupies ~min_fill_h of output height (capped at <=1.65x zoom for crispness)
    desired_crop_h = max(subj_h / min_fill_h, (subj_w / 0.62) / target_ratio, h / 1.65)
    crop_h = min(float(h), desired_crop_h)
    crop_w = crop_h * target_ratio
    if crop_w > w:
        crop_w = float(w)
        crop_h = crop_w / target_ratio

    # Place subject center at `vertical_bias` (e.g. 0.52 for clean shots, 0.58 if leaving top title room)
    left = int(round(np.clip(cx - crop_w * 0.5, 0, w - crop_w)))
    top = int(round(np.clip(cy - crop_h * vertical_bias, 0, h - crop_h)))

    # Safety clamp so subject bbox + 6% breathing margin never clips!
    margin_y = subj_h * 0.08
    if top > by0 * h - margin_y:
        top = max(0, int(round(by0 * h - margin_y)))
    if top + crop_h < by1 * h + margin_y:
        top = min(int(h - crop_h), int(round(by1 * h + margin_y - crop_h)))

    cropped = im.crop((left, top, int(round(left + crop_w)), int(round(top + crop_h))))
    resized = cropped.resize((target_w, target_h), Image.Resampling.LANCZOS)
    if subj_h / crop_h < 0.48:
        resized = ImageEnhance.Brightness(resized).enhance(1.06)
    resized = ImageEnhance.Contrast(resized).enhance(1.05)
    resized = resized.filter(ImageFilter.UnsharpMask(radius=1.2, percent=38, threshold=3))
    return resized


def scan_inbox_studio_shoots() -> List[Dict]:
    """
    Discover BOTH new flat `01_Inbox_Drop/<ts>_<CODE>_*` sessions (`_manifests/*.json`)
    AND legacy `01_Inbox_Drop/Studio_*` folders.
    """
    shoots: List[Dict] = []
    if not INBOX_DIR.exists():
        return shoots

    # 1. Scan flat sessions backed by `_manifests/*.json` or `<YYYYMMDD_HHMMSS>_*` prefixes
    manifest_by_ts: Dict[str, Tuple[Path, Dict]] = {}
    if MANIFESTS_DIR.exists():
        for mp in sorted(MANIFESTS_DIR.glob("*.json")):
            try:
                m_data = json.loads(mp.read_text(encoding="utf-8"))
                m_ts = "_".join(mp.stem.split("_")[:2])
                manifest_by_ts[m_ts] = (mp, m_data)
            except Exception:
                pass

    grouped_files: Dict[str, List[Path]] = {}
    ts_re = re.compile(r"^(\d{8}_\d{6})_(.+)$")
    for f in sorted(INBOX_DIR.iterdir()):
        if not f.is_file():
            continue
        m = ts_re.match(f.name)
        if m:
            grouped_files.setdefault(m.group(1), []).append(f)

    all_targets_cache: Optional[List[Dict[str, object]]] = None

    def _get_targets() -> List[Dict[str, object]]:
        nonlocal all_targets_cache
        if all_targets_cache is None:
            all_targets_cache = list_all_project_targets(include_completed=True, include_cosplay_packs=True)
        return all_targets_cache

    for ts_key, files in sorted(grouped_files.items()):
        mp_tuple = manifest_by_ts.get(ts_key)
        manifest_path = mp_tuple[0] if mp_tuple else None
        manifest = mp_tuple[1] if mp_tuple else {}
        imgs = [p for p in files if p.suffix.lower() in {".jpg", ".jpeg", ".png"} and "contact_sheet" not in p.name.lower()]
        vids = [p for p in files if p.suffix.lower() == ".mp4"]
        suggestion = suggest_target_for_manifest(manifest, files[0].name, targets=_get_targets())
        metrics = manifest.get("metrics") or {}
        shoots.append(
            {
                "mode": "flat",
                "session_ts": ts_key,
                "folder": manifest_path.stem if manifest_path else ts_key,
                "manifest_path": str(manifest_path) if manifest_path else "",
                "files": [p.name for p in files],
                "created_at": manifest.get("created_at", ts_key),
                "subject_tag": manifest.get("subject_tag", files[0].stem),
                "model_id": manifest.get("model_id", ""),
                "hero_pick": manifest.get("hero_pick", 1),
                "top_picks": manifest.get("top_picks", []),
                "image_count": len(imgs),
                "video_count": len(vids),
                "prop_color": metrics.get("prop_color_name", ""),
                "glare_pct": metrics.get("glare_pct", 0.0),
                "subject_luma": metrics.get("subject_luma", 0.0),
                "diagnostics": metrics.get("diagnostics", []),
                "suggested_target": suggestion,
            }
        )

    # 2. Legacy `Studio_*` folders
    for d in sorted(INBOX_DIR.iterdir()):
        if not d.is_dir() or not d.name.startswith("Studio_"):
            continue
        manifest_path = d / "shoot_manifest.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.exists() else {}
        imgs = sorted([p for p in d.iterdir() if p.is_file() and p.suffix.lower() in {".jpg", ".jpeg", ".png"}])
        suggestion = suggest_target_for_manifest(manifest, d.name, targets=_get_targets())
        metrics = manifest.get("metrics") or {}
        shoots.append(
            {
                "mode": "legacy_folder",
                "session_ts": d.name,
                "folder": d.name,
                "manifest_path": str(manifest_path) if manifest_path.exists() else "",
                "files": [p.name for p in imgs],
                "created_at": manifest.get("created_at", ""),
                "subject_tag": manifest.get("subject_tag", d.name),
                "model_id": manifest.get("model_id", ""),
                "hero_pick": 1,
                "top_picks": [],
                "image_count": len(imgs),
                "video_count": 0,
                "prop_color": metrics.get("prop_color_name", ""),
                "glare_pct": metrics.get("glare_pct", 0.0),
                "subject_luma": metrics.get("subject_luma", 0.0),
                "diagnostics": metrics.get("diagnostics", []),
                "suggested_target": suggestion,
            }
        )
    return shoots


def _parse_flat_shot_groups(session_files: List[Path], session_ts: str, hero_tile: int) -> List[Dict[str, object]]:
    """
    Pair up `_4x3_MW.jpg` + `_4x5_IG.jpg` (or single `_master.jpg`) per shot and compute
    sharpness/exposure/angle/tile metadata so we can pick the Top 4-5 diverse shots.
    """
    groups: Dict[str, Dict[str, object]] = {}
    for p in session_files:
        low = p.name.lower()
        if p.suffix.lower() not in {".jpg", ".jpeg", ".png"} or "contact_sheet" in low:
            continue
        base = re.sub(r"_(?:4x3_mw|4x5_ig|master(?:_\d+x\d+)?)$", "", p.stem, flags=re.IGNORECASE)
        entry = groups.setdefault(base, {"base": base, "session_ts": session_ts, "mw_path": None, "ig_path": None})
        if low.endswith("_4x5_ig.jpg"):
            entry["ig_path"] = p
        else:
            entry["mw_path"] = p

    parsed: List[Dict[str, object]] = []
    for base, g in sorted(groups.items()):
        src = g["mw_path"] or g["ig_path"]
        if src is None:
            continue
        deg_m = re.search(r"_(\d+)deg_", base, re.IGNORECASE)
        tile_m = re.search(r"tile(\d+)", base, re.IGNORECASE)
        shot_m = re.search(r"(?:shot|pick)(\d+)", base, re.IGNORECASE)
        slug_m = re.search(r"tile\d+_([a-z0-9_]+)$", base, re.IGNORECASE)

        deg = int(deg_m.group(1)) if deg_m else 0
        tile = int(tile_m.group(1)) if tile_m else 0
        shot_idx = int(shot_m.group(1)) if shot_m else 99
        slug = slug_m.group(1) if slug_m else base.split("_")[-1]
        is_manifest_hero = ("_hero_" in base.lower()) or (shot_idx == 1) or (deg == 0 and tile == hero_tile)

        q = compute_subject_bbox_and_quality(src)
        parsed.append(
            {
                **g,
                "deg": deg,
                "tile": tile,
                "shot_idx": shot_idx,
                "slug": slug,
                "is_manifest_hero": is_manifest_hero,
                **q,
            }
        )
    return parsed


def select_curated_winners(candidates: List[Dict[str, object]], max_picks: int = 5) -> List[Dict[str, object]]:
    """
    Pick `max_picks` (default 5) crisp, well-exposed shots maximizing BOTH angle coverage
    (0°, 80°, 175°/270°) AND lighting look diversity (e.g. ice_rim_warm_key + teal_and_gold + grazing_ice).
    Shot #1 returned is guaranteed to be the strongest overall HERO shot!
    """
    if not candidates:
        return []

    # Rank overall Hero among 0° / 80° candidates (slight bonus if manifest marked it hero & well-exposed)
    def hero_rank(c: Dict[str, object]) -> float:
        bonus = 35.0 if (c["is_manifest_hero"] and float(c["subj_luma"]) >= 45.0) else 0.0
        deg_bonus = 20.0 if c["deg"] == 0 else (10.0 if c["deg"] == 80 else -25.0)
        return float(c["score"]) + bonus + deg_bonus

    ranked_all = sorted(candidates, key=lambda c: float(c["score"]), reverse=True)
    hero = max(candidates, key=hero_rank)
    picked: List[Dict[str, object]] = [hero]
    used_bases = {hero["base"]}

    # Slot 2: Best contrasting lighting look at 0° (different `tile` from Hero!)
    zero_alt = [
        c for c in ranked_all
        if c["base"] not in used_bases and c["deg"] == 0 and c["tile"] != hero["tile"] and float(c["subj_luma"]) >= 38.0
    ]
    if zero_alt:
        picked.append(zero_alt[0])
        used_bases.add(zero_alt[0]["base"])

    # Slot 3: Best 80° 3/4 turnaround angle
    ang_80 = [c for c in ranked_all if c["base"] not in used_bases and c["deg"] in (75, 80, 90)]
    if ang_80:
        # Prefer a lighting tile not yet over-represented if scores are close
        used_tiles = {p["tile"] for p in picked}
        diverse_80 = [c for c in ang_80 if c["tile"] not in used_tiles and float(c["score"]) >= float(ang_80[0]["score"]) - 65.0]
        choice = diverse_80[0] if diverse_80 else ang_80[0]
        picked.append(choice)
        used_bases.add(choice["base"])

    # Slot 4: Best 270° or 175° opposite/rear turnaround angle
    ang_back = [c for c in ranked_all if c["base"] not in used_bases and c["deg"] in (175, 180, 270)]
    if ang_back:
        picked.append(ang_back[0])
        used_bases.add(ang_back[0]["base"])

    # Slot 5+: Fill up to `max_picks` with highest-scoring distinct angle or distinct lighting palette
    for c in ranked_all:
        if len(picked) >= max_picks:
            break
        if c["base"] in used_bases:
            continue
        # Avoid near-duplicate (same deg AND same tile from a repeat test run)
        if any(p["deg"] == c["deg"] and p["tile"] == c["tile"] for p in picked):
            continue
        picked.append(c)
        used_bases.add(c["base"])

    return picked


def ingest_target_from_inbox(
    target_query: str,
    max_picks: int = 5,
    velvet_cleanup: bool = True,
    purge_inbox: bool = True,
    include_ig: Optional[bool] = None,
    auto_promote: bool = False,
) -> Dict[str, object]:
    """
    Curate all flat `01_Inbox_Drop/` sessions matching `target_query` (e.g. `MW_19`, `MW_106-C001`, `shiroko`),
    export `max_picks` polished 4:3 (`2400x1800`) studio stills (+ 4:5 `1440x1800` when `include_ig` is enabled)
    + best 360° MP4s, tag `01_EmberStage_HERO_...`, purge unpicked Inbox clutter, and optionally auto-promote
    primed cosplay accessory packs (`MakerWorld_Primed/` -> `MakerWorld_Ready/` + `Facebook_And_Community_Ready/`).
    """
    targets = list_all_project_targets(include_completed=True, include_cosplay_packs=True)
    chosen = resolve_target(target_query, targets=targets)
    if not chosen:
        raise ValueError(f"Could not resolve target project for '{target_query}'.")

    def _shoot_matches_chosen(shoot: Dict) -> bool:
        sug = shoot.get("suggested_target")
        if sug and sug.get("id") == chosen["id"]:
            return True
        raw_mid = str(shoot.get("model_id") or "").strip()
        if not raw_mid:
            return False
        if raw_mid.lower() == str(chosen["id"]).lower():
            return True
        resolved_mid = resolve_target(raw_mid, targets=targets)
        return bool(resolved_mid and resolved_mid["id"] == chosen["id"])

    shoots = [s for s in scan_inbox_studio_shoots() if s["mode"] == "flat" and _shoot_matches_chosen(s)]
    if not shoots:
        raise FileNotFoundError(f"No flat EmberStage shoots found in 01_Inbox_Drop for {chosen['id']}.")

    all_candidates: List[Dict[str, object]] = []
    all_mw_videos: List[Path] = []
    all_ig_videos: List[Path] = []
    all_session_files: List[Path] = []
    manifest_paths: List[Path] = []

    for s in shoots:
        s_files = [INBOX_DIR / fn for fn in s["files"] if (INBOX_DIR / fn).exists()]
        all_session_files.extend(s_files)
        if s["manifest_path"]:
            mp = Path(s["manifest_path"])
            if mp.exists():
                manifest_paths.append(mp)
        all_candidates.extend(_parse_flat_shot_groups(s_files, s["session_ts"], int(s.get("hero_pick") or 1)))
        for f in s_files:
            if f.suffix.lower() == ".mp4":
                if "_4x5_ig" in f.name.lower():
                    all_ig_videos.append(f)
                else:
                    all_mw_videos.append(f)

    winners = select_curated_winners(all_candidates, max_picks=max_picks)
    if not winners:
        raise RuntimeError(f"No valid still images found across {len(shoots)} session(s) for {chosen['id']}.")

    is_cosplay_pack = bool(chosen.get("is_cosplay_pack"))
    export_ig = (not is_cosplay_pack) if include_ig is None else bool(include_ig)

    model_dir = DRIVE_ROOT / str(chosen["rel_path"])
    photos_dir = DRIVE_ROOT / str(chosen["photos_rel"])
    ig_stage_dir = model_dir / "Instagram_Ready" / "_EmberStage_4x5_Sources"
    photos_dir.mkdir(parents=True, exist_ok=True)
    if export_ig:
        ig_stage_dir.mkdir(parents=True, exist_ok=True)

    saved_mw: List[str] = []
    saved_ig: List[str] = []

    for idx, w_item in enumerate(winners, start=1):
        role = "HERO" if idx == 1 else f"Shot{idx:02d}"
        deg = w_item["deg"]
        slug = w_item["slug"]
        mw_src = w_item["mw_path"] or w_item["ig_path"]
        ig_src = w_item["ig_path"] or w_item["mw_path"]

        mw_img = smart_frame_and_polish(mw_src, 2400, 1800, min_fill_h=0.54, vertical_bias=0.52, velvet_cleanup=velvet_cleanup)
        if is_cosplay_pack and idx >= 3:
            # Avoid `^03_` / `^04_` CAD proof prefix filters in promote_primed_to_ready.py
            mw_name = f"EmberStage_{idx:02d}_{role}_{deg}deg_{slug}_4x3_2400x1800.jpg"
        else:
            mw_name = f"{idx:02d}_EmberStage_{role}_{deg}deg_{slug}_4x3_2400x1800.jpg"
        mw_img.save(photos_dir / mw_name, "JPEG", quality=95, optimize=True)
        saved_mw.append(mw_name)

        if export_ig:
            ig_img = smart_frame_and_polish(ig_src, 1440, 1800, min_fill_h=0.50, vertical_bias=0.52, velvet_cleanup=velvet_cleanup)
            ig_name = f"{idx:02d}_EmberStage_{role}_{deg}deg_{slug}_4x5_1440x1800.jpg"
            ig_img.save(ig_stage_dir / ig_name, "JPEG", quality=95, optimize=True)
            saved_ig.append(ig_name)

    # Pick spin video matching Hero's session if possible, otherwise largest/crispest MP4
    hero_ts = winners[0]["session_ts"]
    if all_mw_videos:
        best_mw_vid = next((v for v in all_mw_videos if v.name.startswith(hero_ts)), max(all_mw_videos, key=lambda p: p.stat().st_size))
        dst_mw_vid = photos_dir / "06_EmberStage_360_Spin_4x3.mp4"
        shutil.copy2(best_mw_vid, dst_mw_vid)
        saved_mw.append(dst_mw_vid.name)
    if export_ig and all_ig_videos:
        best_ig_vid = next((v for v in all_ig_videos if v.name.startswith(hero_ts)), max(all_ig_videos, key=lambda p: p.stat().st_size))
        dst_ig_vid = ig_stage_dir / "06_EmberStage_360_Spin_4x5.mp4"
        shutil.copy2(best_ig_vid, dst_ig_vid)
        saved_ig.append(dst_ig_vid.name)

    purged_count = 0
    if purge_inbox:
        for mp in manifest_paths:
            if mp.exists():
                mp.unlink()
        for sf in all_session_files:
            if sf.exists():
                sf.unlink()
                purged_count += 1
        # Clean up _culled files matching merged sessions and remove _manifests/_culled if empty
        if CULLED_INBOX_DIR.exists():
            for cf in list(CULLED_INBOX_DIR.iterdir()):
                if cf.is_file() and any(cf.name.startswith(s["session_ts"]) for s in shoots):
                    cf.unlink()
            if not any(CULLED_INBOX_DIR.iterdir()):
                CULLED_INBOX_DIR.rmdir()
        if MANIFESTS_DIR.exists() and not any(MANIFESTS_DIR.iterdir()):
            MANIFESTS_DIR.rmdir()

    promotion_result: Optional[Dict[str, object]] = None
    if auto_promote and is_cosplay_pack:
        primed_dir = model_dir / "MakerWorld_Primed"
        if primed_dir.is_dir():
            try:
                import promote_primed_to_ready as promo_mod

                series_code = str(chosen.get("series_code") or "")
                char_code = str(chosen.get("char_code") or "")
                if not (series_code and char_code):
                    m_id = re.match(r"^(MW_\d+)-(C\d{3})$", str(chosen["id"]), re.IGNORECASE)
                    if m_id:
                        series_code, char_code = m_id.group(1).upper(), m_id.group(2).upper()

                promotion_result = promo_mod.promote_primed_to_ready(
                    series=series_code,
                    code=char_code,
                    photos_dir=photos_dir,
                    dry_run=False,
                    no_sync=False,
                    drive_root=DRIVE_ROOT,
                )
            except Exception as exc:
                promotion_result = {
                    "ok": False,
                    "promoted": False,
                    "error": str(exc),
                }
        else:
            promotion_result = {
                "ok": False,
                "promoted": False,
                "skipped": True,
                "reason": f"MakerWorld_Primed/ directory not found in {model_dir}",
            }

    export_pi_model_catalog()
    summary: Dict[str, object] = {
        "target_id": chosen["id"],
        "is_cosplay_pack": is_cosplay_pack,
        "sessions_merged": [s["session_ts"] for s in shoots],
        "photos_dir": str(photos_dir),
        "saved_mw_4x3": saved_mw,
        "saved_ig_4x5": saved_ig,
        "purged_inbox_files": purged_count,
    }
    if promotion_result is not None:
        summary["promotion"] = promotion_result
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description="EmberStage Curated Studio Shoot Ingest & Polish")
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("scan", help="Scan 01_Inbox_Drop for flat & folder EmberStage shoots and sync Pi catalog")
    sync_p = sub.add_parser("sync-catalog", help="Export cosplaydad_models.json to 09_EmberStage_Studio_Lighting_Rig")
    sync_p.add_argument(
        "--include-cosplay-packs",
        choices=["none", "primed", "all"],
        default="none",
        help="Include nested MW_100-MW_117 cosplay packs in Pi 5 catalog (default: none)",
    )
    sync_p.add_argument(
        "--include-primed-cosplay",
        action="store_true",
        help="Shortcut for --include-cosplay-packs primed",
    )

    ing = sub.add_parser("ingest", help="Curate top 4-5 shots for a target model and purge Inbox burst clutter")
    ing.add_argument("--target", required=True, help="Target ID, code, or character slug (e.g. MW_19, MW_106-C001, shiroko)")
    ing.add_argument("--max-picks", type=int, default=5, help="Max studio stills to keep (default: 5)")
    ing.add_argument("--no-velvet-clean", action="store_true", help="Skip dark-velvet lint despeckle")
    ing.add_argument("--keep-in-inbox", action="store_true", help="Keep raw burst files in 01_Inbox_Drop")
    ing.add_argument(
        "--include-ig",
        action="store_true",
        help="Force-create Instagram_Ready/ 4:5 crops (disabled by default on cosplay accessory packs)",
    )
    ing.add_argument(
        "--no-ig",
        action="store_true",
        help="Skip Instagram_Ready/ 4:5 crops even on legacy MW_01-MW_99 models",
    )
    ing.add_argument(
        "--auto-promote",
        action="store_true",
        help="Auto-promote primed cosplay packs (MakerWorld_Primed -> MakerWorld_Ready + Facebook_And_Community_Ready)",
    )

    args = parser.parse_args()
    if args.cmd == "sync-catalog":
        mode = args.include_cosplay_packs
        if args.include_primed_cosplay and mode == "none":
            mode = "primed"
        out = export_pi_model_catalog(include_cosplay_packs=mode)
        print(f"[EmberStage] Synced model catalog (cosplay_packs={mode}) -> {out}")
    elif args.cmd == "scan":
        cat = export_pi_model_catalog()
        if cat:
            print(f"[EmberStage] Updated Pi 5 model picker catalog ({cat.name})")
        shoots = scan_inbox_studio_shoots()
        if not shoots:
            print("[EmberStage] No EmberStage capture sessions waiting in 01_Inbox_Drop.")
            return
        print(f"[EmberStage] Found {len(shoots)} capture session(s) in 01_Inbox_Drop:")
        for s in shoots:
            sug = s["suggested_target"]["id"] if s["suggested_target"] else "UNMATCHED (pass --target)"
            print(
                f"  • [{s['mode']}] {s['session_ts']} ({s['image_count']} imgs, {s['video_count']} mp4s, "
                f"hero=#{s['hero_pick']}) -> {sug}"
            )
    elif args.cmd == "ingest":
        if args.include_ig:
            include_ig_opt: Optional[bool] = True
        elif args.no_ig:
            include_ig_opt = False
        else:
            include_ig_opt = None
        res = ingest_target_from_inbox(
            target_query=args.target,
            max_picks=args.max_picks,
            velvet_cleanup=not args.no_velvet_clean,
            purge_inbox=not args.keep_in_inbox,
            include_ig=include_ig_opt,
            auto_promote=args.auto_promote,
        )
        print(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()
