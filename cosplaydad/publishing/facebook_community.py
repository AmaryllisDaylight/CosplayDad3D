#!/usr/bin/env python3
"""
Reusable `Facebook_And_Community_Ready/` Distribution Kit Builder for @CosplayDad3D
===================================================================================
Extends our manual copy-paste packaging system (`MakerWorld_Ready/` + `Instagram_Ready/`)
with a third sibling folder: `<Model_Folder>/Facebook_And_Community_Ready/`.

CRITICAL GUARDRAILS:
1. ZERO AUTOMATED POSTING / ZERO BOTS: Pure manual 1-folder copy-paste kit (`python-docx`
   guide with `--- START COPY ---` / `--- END COPY ---` blocks + pre-numbered clean media).
2. TWO-STAGE HONESTY (`MAKERWORLD_READY_PLAYBOOK.md`): Copies ONLY clean, un-annotated real-life
   physical print photos and clean text-free videos. Never copies CAD renders, Blender story
   slides, covers with header badges, or CTA cards. If a project (e.g. `MW_60`) has zero real
   physical print photos yet, generates `00_FACEBOOK_GROUP_BRAG_GUIDE.docx` in Stage-1
   `PENDING REAL PRINT PHOTOS` status and leaves media slots empty.
3. ZERO URLs IN MAIN POST BODIES: Automatically asserts that every main post body block
   contains zero external URLs or domain links to avoid Meta's outbound-link reach throttle
   and group auto-mod filters.

CLI Usage:
    python scripts/build_facebook_community_ready.py MW_19 --archetype holiday_gag
    python scripts/build_facebook_community_ready.py MW_60 --archetype cosplay_led
    python scripts/build_facebook_community_ready.py MW_70 --archetype utility_parametric
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
from dataclasses import dataclass, field
from pathlib import Path

import docx
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import parse_xml
from docx.oxml.ns import nsdecls
from docx.shared import Pt, RGBColor
from PIL import Image

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from path_config import find_drive_root  # noqa: E402

URL_PLACEHOLDER = "[PASTE_LIVE_MAKERWORLD_URL_HERE]"
IG_PROFILE_URL = "https://www.instagram.com/cosplaydad3d/"

ARCHETYPES = ("cosplay_led", "holiday_gag", "utility_parametric", "bookish_shelf")

# Strict blocklist preventing any annotated graphic, cover card, CAD render, or story slide
# from ever entering `Facebook_And_Community_Ready/`.
BANNED_MEDIA_RE = re.compile(
    r"(cover|gallery|callout|showcase|story|verify|matcap|clay[_-]?render|"
    r"native[_-]?render|cta|infographic|exploded|x[_-]?ray|multiplate|twoplate|"
    r"12piece|bento|banner|preview|_sheet|ig_reel|01_ig_hero|06_ig_)",
    re.IGNORECASE,
)

PEI_HINT_RE = re.compile(
    r"(pei|build[_-]?plate|fresh[_-]?print|raw[_-]?print|bed)",
    re.IGNORECASE,
)

HERO_HINT_RE = re.compile(
    r"(reallife_1|hero|tree_hero|dark_hero|tealgold|teal_and_gold|lit|glow)",
    re.IGNORECASE,
)

URL_DETECTOR_RE = re.compile(
    r"(https?://|www\.|makerworld\.com|instagram\.com|facebook\.com|reddit\.com|"
    r"\b[a-z0-9-]+\.(?:com|org|net|io|app|gg|ly|me)(?:/|\b))",
    re.IGNORECASE,
)


@dataclass
class CleanMediaSelection:
    is_stage1: bool = True
    hero_photo: Path | None = None
    pei_photo: Path | None = None
    context_photo: Path | None = None
    clean_video: Path | None = None
    has_true_pei_shot: bool = False


@dataclass
class ModelSpecs:
    folder_path: Path
    folder_name: str
    short_id: str
    mw_title: str
    archetype: str
    sub_flavor: str  # 'gag_prank', 'holiday_decor', 'led_prop', 'wearable_armor', 'parametric_utility'
    file_note: str = ""
    lead_story: str = ""
    highlights: list[str] = field(default_factory=list)
    layer_height: str = "0.16 mm – 0.20 mm"
    walls: str = "3 walls"
    infill: str = "10%–15% Gyroid"
    supports: str = "See Bambu .3mf profile"
    filament: str = "PLA / Silk PLA / PETG"
    profile_summary: str = ""
    tags_text: str = ""
    is_scad: bool = False
    is_led_esp32: bool = False
    has_pdf_guide: bool = False
    live_mw_url: str = URL_PLACEHOLDER


def resolve_model_folder(target: str, drive_root: Path | None = None) -> Path:
    """
    Resolve a short ID (`MW_19`, `MW_60`, `MW_60_XL`), folder name, or path
    across `04_MakerWorld_Models/`, `07_Universal_Tabletop_Base_And_Tray_Suite/`,
    and `06_Parametric_Suites/`.
    """
    root = drive_root or find_drive_root()
    direct = Path(target)
    if direct.exists() and direct.is_dir():
        return direct.resolve()

    rel_try = root / target
    if rel_try.exists() and rel_try.is_dir():
        return rel_try.resolve()

    search_roots = [
        root / "04_MakerWorld_Models",
        root / "07_Universal_Tabletop_Base_And_Tray_Suite",
        root / "06_Parametric_Suites",
    ]
    candidates: list[Path] = []
    for sr in search_roots:
        if sr.exists():
            candidates.extend([d for d in sorted(sr.iterdir()) if d.is_dir()])

    q = target.strip().lower()
    q_norm = re.sub(r"[^a-z0-9]+", "_", q).strip("_")

    # 1. Exact folder name match
    for c in candidates:
        if c.name.lower() == q:
            return c

    # 2. Exact MW prefix match (e.g. `MW_19` or `MW_60`)
    mw_m = re.match(r"^(mw_?\d+[a-z]*)$", q_norm)
    if mw_m:
        raw_num = re.findall(r"\d+", q_norm)[0]
        prefix_re = re.compile(rf"^mw_0*{int(raw_num)}(?:a|al)?_", re.IGNORECASE)
        matches = [c for c in candidates if prefix_re.match(c.name)]
        if len(matches) == 1:
            return matches[0]
        if len(matches) > 1:
            # For MW_60 (3 sibling kits), prefer the base prop folder over XL / Wall_Hook
            non_variant = [
                c for c in matches
                if "xl" not in c.name.lower() and "hook" not in c.name.lower()
            ]
            return non_variant[0] if non_variant else matches[0]

    # 3. Token / substring match (handles `MW_60_XL`, `MW_60_Wall_Hook`, `01_Universal_Miniature_Bases`, `Hype_Chain`)
    tokens = [t for t in q_norm.split("_") if t]
    scored: list[tuple[int, int, Path]] = []
    for c in candidates:
        cn = re.sub(r"[^a-z0-9]+", "_", c.name.lower()).strip("_")
        if all(tok in cn for tok in tokens):
            scored.append((len(tokens), -len(c.name), c))
        elif q in c.name.lower():
            scored.append((1, -len(c.name), c))
    if scored:
        scored.sort(reverse=True)
        return scored[0][2]

    raise FileNotFoundError(
        f"Could not resolve model folder '{target}' under {root}. "
        "Pass an MW ID (e.g. MW_19), folder name, or full path."
    )


def load_registered_url(model_dir: Path, drive_root: Path) -> str:
    """Look up an already-published MakerWorld URL in `live_makerworld_links.json` if available."""
    reg_path = drive_root / "08_Instagram_Advertising_And_MakerWorld_Funnel" / "live_makerworld_links.json"
    if not reg_path.exists():
        return URL_PLACEHOLDER
    try:
        data = json.loads(reg_path.read_text(encoding="utf-8"))
        models = data.get("models", {})
        entry = models.get(model_dir.name)
        if isinstance(entry, dict) and entry.get("url"):
            return str(entry["url"]).strip()
    except Exception:
        pass
    return URL_PLACEHOLDER


def _is_clean_photo(p: Path) -> bool:
    if not p.is_file():
        return False
    if p.suffix.lower() not in {".jpg", ".jpeg", ".png"}:
        return False
    if BANNED_MEDIA_RE.search(p.name):
        return False
    return True


def _is_clean_video(p: Path) -> bool:
    if not p.is_file() or p.suffix.lower() != ".mp4":
        return False
    name_l = p.name.lower()
    if "reel" in name_l or "cta" in name_l or "ad" in name_l or "story" in name_l:
        return False
    if BANNED_MEDIA_RE.search(p.name):
        return False
    return True


def select_clean_media(model_dir: Path) -> CleanMediaSelection:
    """
    Selects ONLY clean, un-annotated real-life physical print photos and clean text-free video.
    Triggers Stage-1 (`is_stage1=True`) automatically when zero clean physical photos exist.
    """
    mw_ready = model_dir / "MakerWorld_Ready"
    rp_dir = model_dir / "07_Real_Print_Photos"
    ig_ready = model_dir / "Instagram_Ready"

    # 1. Prefer `MakerWorld_Ready/03_..05*_RealLife_*` (already retouched & Playbook-verified NO TEXT!)
    mw_reallife: list[Path] = []
    if mw_ready.exists():
        for p in sorted(mw_ready.iterdir()):
            if _is_clean_photo(p) and re.match(r"^0[345][a-z]?_reallife_", p.name, re.IGNORECASE):
                mw_reallife.append(p)

    # 2. Check `07_Real_Print_Photos/` ONLY if `MakerWorld_Ready` exists with real covers OR has no MakerWorld_Ready yet.
    # If `MakerWorld_Ready` exists and intentionally omitted `01_..05_` (Stage-1 pattern like `MW_60`),
    # verify any `07_Real_Print_Photos` file is genuinely a real photo, never a `Verify` / `Story` / `MatCap` render.
    rp_clean: list[Path] = []
    if rp_dir.exists():
        for p in sorted(rp_dir.iterdir()):
            if _is_clean_photo(p):
                rp_clean.append(p)

    pool: list[Path] = list(mw_reallife)
    if not pool:
        # If `MakerWorld_Ready` exists and has `06_Gallery_*` but ZERO `01_..05_`, only accept `07_Real_Print_Photos`
        # if they are real camera/EmberStage/PEI photos (not `.png` CAD renders).
        mw_is_explicit_stage1 = (
            mw_ready.exists()
            and not any(mw_ready.glob("01_Cover*"))
            and any(mw_ready.glob("06_Gallery*"))
        )
        if mw_is_explicit_stage1:
            pool = [
                p for p in rp_clean
                if p.suffix.lower() in {".jpg", ".jpeg"}
                and re.search(r"(emberstage|pei|build_plate|real_print|img_|dsc_)", p.name, re.IGNORECASE)
            ]
        else:
            pool = rp_clean

    if not pool:
        return CleanMediaSelection(is_stage1=True)

    # Supplement pool with extra distinct clean photos from `07_Real_Print_Photos/` if `pool` has < 3
    seen_names = {p.name.lower() for p in pool}
    for p in rp_clean:
        if len(pool) >= 4:
            break
        if p.name.lower() not in seen_names and p.suffix.lower() in {".jpg", ".jpeg"}:
            pool.append(p)
            seen_names.add(p.name.lower())

    # Map Slot 02 (PEI Build Plate / Raw Print Proof) first so Hero and Context don't duplicate it
    pei_candidates = [p for p in pool if PEI_HINT_RE.search(p.name)]
    if not pei_candidates:
        # Check `07_Real_Print_Photos` specifically for a PEI / Build Plate photo even if `MakerWorld_Ready` had 3 other shots
        pei_from_rp = [p for p in rp_clean if PEI_HINT_RE.search(p.name)]
        if pei_from_rp:
            pei_candidates = pei_from_rp

    has_true_pei = bool(pei_candidates)
    pei_photo = pei_candidates[0] if pei_candidates else None

    remaining = [p for p in pool if p != pei_photo]

    # Map Slot 01 (Hero Real Print)
    hero_candidates = [p for p in remaining if HERO_HINT_RE.search(p.name)]
    hero_photo = hero_candidates[0] if hero_candidates else (remaining[0] if remaining else pei_photo)

    remaining_after_hero = [p for p in remaining if p != hero_photo]

    # If no explicit PEI photo existed, use `05_RealLife_*` or last remaining clean photo as Slot 02 fallback
    if pei_photo is None and remaining_after_hero:
        slot5 = [p for p in remaining_after_hero if p.name.startswith("05")]
        pei_photo = slot5[0] if slot5 else remaining_after_hero[-1]
        remaining_after_hero = [p for p in remaining_after_hero if p != pei_photo]

    # Map Slot 03 (Context / WIP / 2nd Angle)
    context_photo = remaining_after_hero[0] if remaining_after_hero else None

    # Map Slot 04 (Clean Text-Free Video `.mp4`)
    video_candidates: list[Path] = []
    for vdir in (mw_ready, rp_dir, ig_ready):
        if vdir.exists():
            for vp in sorted(vdir.iterdir()):
                if _is_clean_video(vp):
                    # Prefer 360 turntable spins or explicit `no_text` clips
                    if re.search(r"(360|spin|turntable|no_text)", vp.name, re.IGNORECASE):
                        video_candidates.append(vp)
    clean_video = video_candidates[0] if video_candidates else None

    return CleanMediaSelection(
        is_stage1=False,
        hero_photo=hero_photo,
        pei_photo=pei_photo,
        context_photo=context_photo,
        clean_video=clean_video,
        has_true_pei_shot=has_true_pei,
    )


def _clean_title_line(raw: str) -> str:
    txt = raw.strip()
    # Handle `Option 1 [47/50 chars]: Flinns Lantern 13in LED Prop + PDF Guide & Code`
    m_opt = re.match(r"^Option\s*\d+\s*\[\d+/50[^\]]*\]\s*:\s*(.+)$", txt, re.IGNORECASE)
    if m_opt:
        txt = m_opt.group(1).strip()
    # Strip trailing `[48/50 chars]` and `[RECOMMENDED]`
    txt = re.sub(r"\s*\[\d+\s*/\s*50[^\]]*\]", "", txt, flags=re.IGNORECASE)
    txt = re.sub(r"\s*\[RECOMMENDED\]", "", txt, flags=re.IGNORECASE)
    return txt.strip(" -•\t")


def classify_archetype(
    explicit_archetype: str | None,
    folder_name: str,
    tags_text: str,
    is_scad: bool,
    is_led: bool,
) -> tuple[str, str]:
    """Return `(archetype, sub_flavor)`."""
    blob = f"{folder_name} {tags_text}".lower()
    prank_kw = any(k in blob for k in ("prank", "gag", "butt", "middle_finger", "middle finger", "funny", "white elephant"))
    holiday_kw = any(k in blob for k in ("christmas", "ornament", "bauble", "snowflake", "holiday", "festive", "stocking"))
    cosplay_kw = any(
        k in blob
        for k in (
            "lantern", "embercore", "cosplay", "bracer", "pauldron", "mask",
            "armor", "helm", "sword", "grenade", "prop", "visor", "esp32", "soulfire",
        )
    )
    bookish_kw = any(
        k in blob
        for k in (
            "bookshelf", "booknook", "book nook", "shelfsitter", "shelf sitter", "booktok",
            "bookdragon", "book dragon", "darkacademia", "dark academia", "shelfedgecompanions",
            "bookshelfbuddies", "octopus", "gargoyle", "highland_cow", "otter", "hippo",
            "basset", "bunny", "owl", "library_mouse", "goblin", "kitsune",
        )
    )
    utility_kw = any(
        k in blob
        for k in ("cradle", "turntable", "tabletop", "wargam", "movement_tray", "plinth", "converter")
    )

    if explicit_archetype and explicit_archetype in ARCHETYPES:
        arch = explicit_archetype
    elif bookish_kw and not is_scad:
        arch = "bookish_shelf"
    elif holiday_kw and not utility_kw:
        arch = "holiday_gag"
    elif cosplay_kw and not utility_kw:
        arch = "cosplay_led"
    elif utility_kw or is_scad:
        arch = "utility_parametric"
    else:
        arch = "cosplay_led"

    if arch == "bookish_shelf":
        sub = "shelf_companion"
    elif arch == "holiday_gag":
        sub = "gag_prank" if prank_kw else "holiday_decor"
    elif arch == "cosplay_led":
        sub = "led_prop" if is_led else "wearable_armor"
    else:
        sub = "parametric_utility"

    return arch, sub


def extract_model_specs(
    model_dir: Path,
    drive_root: Path,
    explicit_archetype: str | None = None,
) -> ModelSpecs:
    """Extracts authentic bench & print specs from `00_MAKERWORLD_UPLOAD_ANSWERS.docx` and `MODEL_LISTING.md`."""
    folder_name = model_dir.name
    m_id = re.match(r"^(MW_\d+[A-Z]*)", folder_name, re.IGNORECASE)
    short_id = m_id.group(1).upper() if m_id else folder_name

    mw_ready = model_dir / "MakerWorld_Ready"
    mw_docx = mw_ready / "00_MAKERWORLD_UPLOAD_ANSWERS.docx"
    listing_md = model_dir / "MODEL_LISTING.md"

    is_scad = bool(list(model_dir.rglob("*.scad")))
    has_pdf_guide = bool(list(mw_ready.glob("*DOC*.pdf"))) if mw_ready.exists() else False
    is_led = bool(list(mw_ready.glob("*Arduino*.pdf"))) if mw_ready.exists() else False

    mw_title = ""
    file_note = ""
    lead_story = ""
    highlights: list[str] = []
    tags_text = ""
    layer_height = "0.16 mm – 0.20 mm"
    walls = "3 walls"
    infill = "10%–15% Gyroid"
    supports = "Zero supports" if is_scad else "Organic Tree Supports (buildplate only)"
    filament = "PLA / Silk PLA"
    profile_summary = ""

    if mw_docx.exists():
        doc = docx.Document(mw_docx)
        in_copy = False
        expect_titles = False
        for p in doc.paragraphs:
            t = p.text.strip()
            if not t:
                continue
            tl = t.lower()

            if "--- start copy ---" in tl:
                in_copy = True
                continue
            if "--- end copy ---" in tl:
                in_copy = False
                continue

            if not in_copy:
                if "model name" in tl and ("50" in tl or "pick 1" in tl or "options" in tl):
                    expect_titles = True
                    continue
                if expect_titles:
                    if p.style.name.startswith("Heading") or tl.startswith("* category") or tl.startswith("• category"):
                        expect_titles = False
                    elif ("[50/50" in tl or "/50" in tl or "recommended" in tl or tl.startswith("option 1")):
                        cleaned = _clean_title_line(t)
                        if cleaned and (not mw_title or "[recommended]" in tl or tl.startswith("option 1")):
                            if not mw_title or "[recommended]" in tl:
                                mw_title = cleaned
                if "1-line file note" in tl or "file note" in tl:
                    parts = t.split(":", 1)
                    if len(parts) == 2:
                        file_note = parts[1].strip()
                if tl.startswith("tags") or tl.startswith("• tags"):
                    parts = t.split(":", 1)
                    if len(parts) == 2:
                        tags_text = parts[1].strip()
                if "print profile description:" in tl or "profile name:" in tl:
                    parts = t.split(":", 1)
                    if len(parts) == 2 and not profile_summary:
                        profile_summary = parts[1].strip()
            else:
                if p.style.name.startswith("Heading"):
                    continue
                if p.style.name == "List Bullet" or t.startswith("•"):
                    highlights.append(t.lstrip("• ").strip())
                elif not lead_story and not t.startswith("✅") and len(t) > 45:
                    lead_story = t

        # Parse Print Settings or Feature Spec tables
        for tbl in doc.tables:
            if not tbl.rows:
                continue
            hdr0 = tbl.rows[0].cells[0].text.strip().lower()
            if "setting" in hdr0:
                for row in tbl.rows[1:]:
                    if len(row.cells) < 2:
                        continue
                    k = row.cells[0].text.strip().lower()
                    v = " ".join(row.cells[1].text.strip().split())
                    if "layer" in k:
                        layer_height = v
                    elif "wall" in k and "generator" not in k:
                        walls = v
                    elif "infill" in k:
                        infill = v
                    elif "support" in k:
                        supports = v
                    elif "filament" in k:
                        filament = v
            elif "included feature" in hdr0 or "bom" in hdr0:
                for row in tbl.rows[1:]:
                    if len(row.cells) >= 2:
                        feat = row.cells[0].text.strip()
                        spec = row.cells[1].text.strip()
                        highlights.append(f"{feat}: {spec}")
                        if "esp32" in spec.lower() or "sparkle motion" in spec.lower() or "led" in feat.lower():
                            is_led = True

    if listing_md.exists():
        md_txt = listing_md.read_text(encoding="utf-8", errors="replace")
        if not mw_title:
            m_h1 = re.search(r"^#\s+(.+)$", md_txt, re.MULTILINE)
            if m_h1:
                raw_h1 = m_h1.group(1).split("—")[0].strip()
                mw_title = raw_h1[:50].strip()
        if not tags_text:
            m_tags = re.search(r"\*\*Tags\*\*:\s*`([^`]+)`", md_txt)
            if m_tags:
                tags_text = m_tags.group(1).strip()
        if "esp32" in md_txt.lower() or "fire2012" in md_txt.lower() or "ws2812b" in md_txt.lower():
            is_led = True
        if not lead_story:
            m_code = re.search(r"```text\s*(.+?)```", md_txt, re.DOTALL)
            if m_code:
                paras = [ln.strip() for ln in m_code.group(1).splitlines() if len(ln.strip()) > 50]
                if len(paras) >= 2:
                    lead_story = paras[1]
                elif paras:
                    lead_story = paras[0]

    if not mw_title:
        human = re.sub(r"^MW_\d+[A-Z]*_", "", folder_name).replace("_", " ").strip()
        mw_title = human[:50].strip()

    arch, sub_flavor = classify_archetype(
        explicit_archetype=explicit_archetype,
        folder_name=folder_name,
        tags_text=tags_text,
        is_scad=is_scad,
        is_led=is_led,
    )

    live_url = load_registered_url(model_dir, drive_root)

    return ModelSpecs(
        folder_path=model_dir,
        folder_name=folder_name,
        short_id=short_id,
        mw_title=mw_title,
        archetype=arch,
        sub_flavor=sub_flavor,
        file_note=file_note,
        lead_story=lead_story,
        highlights=highlights,
        layer_height=layer_height,
        walls=walls,
        infill=infill,
        supports=supports,
        filament=filament,
        profile_summary=profile_summary,
        tags_text=tags_text,
        is_scad=is_scad,
        is_led_esp32=is_led,
        has_pdf_guide=has_pdf_guide,
        live_mw_url=live_url,
    )


def strip_urls_from_prose(text: str) -> str:
    """Safety sanitizer ensuring no domain/URL slips into scraped description sentences."""
    cleaned = re.sub(r"https?://\S+", "", text)
    cleaned = re.sub(r"\b(?:www\.)?(?:makerworld|instagram|facebook|reddit)\.com\S*", "MakerWorld", cleaned, flags=re.IGNORECASE)
    return re.sub(r"\s{2,}", " ", cleaned).strip()


def assert_zero_urls(block_name: str, post_body: str) -> None:
    m = URL_DETECTOR_RE.search(post_body)
    if m:
        raise ValueError(
            f"GUARDRAIL VIOLATION in '{block_name}': Main post body contains URL/domain '{m.group(0)}'!\n"
            f"Offending text:\n{post_body}"
        )


def get_routing_rows(archetype: str, sub_flavor: str) -> list[tuple[str, str, str, str]]:
    """Return `(Group / Subreddit, Primary Goal, Link Rule, Copy Block to Paste)` rows."""
    if archetype == "cosplay_led":
        return [
            ("Bambu Lab Official Users Group (FB)", "MakerWorld Downloads & Boosts", "Zero URLs in post; link in 1st Comment", "Variant A + 1st Comment A"),
            ("Bambu Lab 3D Printer Owners (FB)", "MakerWorld Downloads & Boosts", "Zero URLs in post; link in 1st Comment", "Variant A + 1st Comment A"),
            ("3D Printed Armor and Weapon Props (FB)", "MakerWorld Downloads & Makes", "Zero URLs in post; link in 1st Comment", "Variant A + 1st Comment A"),
            ("3D Printing Props and Cosplay (FB)", "MakerWorld Downloads + IG Follows", "Zero URLs in post; link in 1st Comment", "Variant B + 1st Comment B"),
            ("Replica Prop Forum (The RPF) FB Community", "IG @cosplaydad3d Follows", "Check mod pin; 1st Comment or Variant C", "Variant B (or Variant C if strict)"),
            ("Cosplay Help and Advice / Cosplay For All (FB)", "IG @cosplaydad3d Follows", "Strict self-promo rules — plain-text safe", "Variant B or Variant C (No-Links)"),
            ("r/BambuLab & r/3Dprinting (Reddit)", "MakerWorld Downloads & Upvotes", "Print photo first; link in comment or plain text", "Variant A (or Variant C)"),
            ("r/cosplayprops (Reddit)", "IG @cosplaydad3d Follows + Makes", "Build breakdown focus; zero sales pitch", "Variant B or Variant C"),
        ]
    if archetype == "holiday_gag":
        crossover_label = (
            "Cat Lover / Funny Gag Gift / Holiday Humor FB Groups"
            if sub_flavor == "gag_prank"
            else "Christmas Decor / Personalized Gift / Pet Parent FB Groups"
        )
        return [
            ("Bambu Lab Official Users Group (FB)", "MakerWorld Downloads & Boosts", "Zero URLs in post; link in 1st Comment", "Variant A + 1st Comment A"),
            ("Bambu Lab 3D Printer Owners (FB)", "MakerWorld Downloads & Boosts", "Zero URLs in post; link in 1st Comment", "Variant A + 1st Comment A"),
            ("3D Printing for Everyone (FB)", "MakerWorld Downloads & Collects", "Zero URLs in post; link in 1st Comment", "Variant A + 1st Comment A"),
            ("3D Printing Club & Maker Hacks (FB)", "MakerWorld Downloads & Boosts", "Zero URLs in post; link in 1st Comment", "Variant A + 1st Comment A"),
            (crossover_label, "IG @cosplaydad3d Follows & Friend Tags", "Zero URLs in post; IG + MW in 1st Comment", "Variant B + 1st Comment B"),
            ("Strict No-Link 3D Printing / Hobby Groups", "Organic MakerWorld Title Searches", "100% ZERO URLs anywhere (post or comments)", "Variant C (100% Mod-Safe)"),
            ("r/BambuLab & r/3Dprinting (Reddit)", "MakerWorld Downloads & Shares", "Real print + PEI plate proof; zero spam", "Variant A or Variant C"),
        ]
    if archetype == "bookish_shelf":
        return [
            ("Bambu Lab Official Users Group (FB)", "MakerWorld Downloads & Boosts", "Zero URLs in post; link in 1st Comment", "Variant A + 1st Comment A"),
            ("Bambu Lab 3D Printer Owners (FB)", "MakerWorld Downloads & Boosts", "Zero URLs in post; link in 1st Comment", "Variant A + 1st Comment A"),
            ("3D Printing for Everyone / 3D Printing Club (FB)", "MakerWorld Downloads & Collects", "Zero URLs in post; link in 1st Comment", "Variant A + 1st Comment A"),
            ("Fantasy Bookshelf Decor / Book Nook & Romantasy Readers (FB)", "IG @cosplaydad3d Follows + Downloads", "Zero URLs in post; IG + MW in 1st Comment", "Variant B + 1st Comment B"),
            ("Dark Academia / Cozy Library & Home Decor DIY Groups (FB)", "IG @cosplaydad3d Follows & Friend Tags", "Check mod pin; 1st Comment or Variant C", "Variant B (or Variant C if strict)"),
            ("r/BambuLab & r/3Dprinting (Reddit)", "MakerWorld Downloads & Upvotes", "Real print + PEI plate photo; link in comment", "Variant A (or Variant C)"),
            ("r/bookshelf & r/DarkAcademia (Reddit)", "Organic Profile / IG Discovery", "Zero self-promo pitch — pure shelf brag", "Variant C (100% Mod-Safe)"),
        ]
    # utility_parametric
    return [
        ("Bambu Lab Official Users Group (FB)", "MakerWorld Customizer Runs & Boosts", "Zero URLs in post; link in 1st Comment", "Variant A + 1st Comment A"),
        ("Bambu Lab 3D Printer Owners (FB)", "MakerWorld Customizer Runs & Boosts", "Zero URLs in post; link in 1st Comment", "Variant A + 1st Comment A"),
        ("Maker Hacks & Functional 3D Printing (FB)", "MakerWorld Downloads & Collects", "Zero URLs in post; link in 1st Comment", "Variant A + 1st Comment A"),
        ("3D Printed Tabletop & Wargaming Terrain Groups (FB)", "MakerWorld Downloads + IG Follows", "Zero URLs in post; link in 1st Comment", "Variant B + 1st Comment B"),
        ("r/BambuLab & r/functionalprint (Reddit)", "MakerWorld Downloads & Upvotes", "Bench problem -> solution demo; link in comment", "Variant A (or Variant C)"),
        ("r/PrintedMinis (Reddit — if tabletop/studio)", "MakerWorld Customizer Runs", "Check weekly promo rule — Variant C safe", "Variant C (100% Mod-Safe)"),
    ]


def build_copy_variants(specs: ModelSpecs) -> dict[str, str]:
    """
    Constructs authentic, zero-marketing bench-brag copy using scraped print & CAD specs.
    Every `*_body` string is guaranteed to have ZERO external URLs.
    """
    story = strip_urls_from_prose(specs.lead_story)
    note = strip_urls_from_prose(specs.file_note)
    h_bullets = [strip_urls_from_prose(b) for b in specs.highlights[:3]]

    lh_short = specs.layer_height.split("(")[0].split("|")[0].strip()
    lh_short = re.sub(r"\s*layers?$", "", lh_short, flags=re.I).strip()
    inf_short = specs.infill.split("(")[0].split("|")[0].strip()
    sup_short = specs.supports.split("(")[0].strip()
    fil_short = specs.filament.split("(")[0].strip()

    # --- VARIANT A: Bambu & 3D Printing Groups (MakerWorld Downloads & Boosts) ---
    if specs.archetype == "holiday_gag" and specs.sub_flavor == "gag_prank":
        hook_a = (
            f"Printed a stealth holiday tree prank on the Bambu Textured PEI plate and had to share how clean the relief came out! "
            f"{story}"
        ).strip()
    elif specs.archetype == "holiday_gag":
        hook_a = (
            f"Dialed in a fresh holiday print off the Textured PEI plate! {story}"
        ).strip()
    elif specs.archetype == "bookish_shelf":
        hook_a = (
            f"Pulled this 1-piece bookshelf companion off the Bambu Textured PEI plate and gave it a quick flat-black primer + warm satin bronze finish! "
            f"{story}"
        ).strip()
    elif specs.archetype == "cosplay_led" and specs.is_led_esp32:
        hook_a = (
            f"Finally got all the tolerances, pure-wall optical diffusers, and internal ESP32 wire routing locked in on this build! "
            f"{story}"
        ).strip()
    elif specs.archetype == "cosplay_led":
        hook_a = (
            f"Fresh cosplay armor/prop pull off the Bambu plate with hidden strap geometry and clean watertight walls! "
            f"{story}"
        ).strip()
    else:
        hook_a = (
            f"Built a parametric problem-solver for the shop bench so I never have to fight rolling parts or one-off sizing again. "
            f"{story}"
        ).strip()

    spec_lines_a = []
    if note:
        spec_lines_a.append(f"• Geometry: {note}")
    elif specs.is_scad:
        spec_lines_a.append("• Geometry: Parametric OpenSCAD Customizer (click Customize on MakerWorld to generate exact sizes in browser)")
    spec_lines_a.append(f"• Slicer Setup: {lh_short} layers | {specs.walls} | {inf_short}")
    spec_lines_a.append(f"• Supports & Bed: {sup_short} on Bambu Textured PEI")
    spec_lines_a.append(f"• Filament Shown / Recommended: {fil_short}")
    if specs.has_pdf_guide:
        spec_lines_a.append("• Docs Included: Full illustrated PDF Build Guide + Non-Affiliate BOM" + (" + pure-ASCII ESP32 Arduino sketch" if specs.is_led_esp32 else ""))

    variant_a_body = (
        f"{hook_a}\n\n"
        f"Quick bench & slicer specs from this print:\n"
        + "\n".join(spec_lines_a)
        + "\n\nDropped the free MakerWorld STL + Bambu .3mf profile link in the first comment if anyone wants to print one!"
    )

    variant_a_comment = (
        f"Free STL + Bambu Studio .3mf Print Profile on MakerWorld:\n"
        f"{specs.live_mw_url}\n\n"
        f"📱 Scrolling on your phone? Tap Collect / Save on MakerWorld so it's waiting in Bambu Studio when you sit down at your PC!"
    )

    # --- VARIANT B: Cosplay, Prop & Crossover Groups (@cosplaydad3d IG Follows) ---
    if specs.sub_flavor == "gag_prank":
        lead_b = (
            f"{story}\n\n"
            f"Finished this one in {fil_short} with an integrated hanging loop so it blends right in with classic metallic tree decor "
            f"from five feet away—until someone walks up close and spots every detail in 360 degrees. "
            f"How long do you think it would take your family to notice this hanging on the tree?"
        )
    elif specs.sub_flavor == "holiday_decor":
        extra_b = f"\n• {h_bullets[0]}" if h_bullets else ""
        lead_b = (
            f"{story}{extra_b}\n\n"
            f"Super fun weekend holiday project in {fil_short}—ready to hang straight off the tree or tie onto wrapped gifts."
        )
    elif specs.sub_flavor == "led_prop":
        feat_b = "\n".join(f"• {b}" for b in h_bullets[:3]) if h_bullets else (
            "• Paint-before-assembly modular cage (zero masking tape!)\n"
            "• Translucent pure-wall optical diffusers + magnetic access door\n"
            "• Smooth animated Fire2012 LED core (cordless battery or USB-C)"
        )
        lead_b = (
            f"{story}\n\n"
            f"Engineered this kit specifically so prop builders don't have to fight masking tape or trapped wires:\n"
            f"{feat_b}"
        )
    elif specs.sub_flavor == "shelf_companion":
        feat_b = "\n".join(f"• {b}" for b in h_bullets[:3]) if h_bullets else (
            "• Planar-trued 0.00 mm wobble shelf base\n"
            "• Prints in 1 solid piece with easy pop-off Organic Tree Supports"
        )
        lead_b = (
            f"{story}\n\n"
            f"Finished this one with a quick coat of flat black primer and a light mist of antique bronze so every sculpted detail pops right next to hardcover books:\n"
            f"{feat_b}"
        )
    elif specs.sub_flavor == "wearable_armor":
        feat_b = "\n".join(f"• {b}" for b in h_bullets[:2]) if h_bullets else (
            "• Contoured ergonomic interior shell sized for real convention wear\n"
            "• Hidden underside 1-inch strap mounts so rigging stays invisible in photos"
        )
        lead_b = f"{story}\n\nKey convention-wearable details:\n{feat_b}"
    else:
        feat_b = "\n".join(f"• {b}" for b in h_bullets[:3]) if h_bullets else f"• Prints support-free in {fil_short}"
        lead_b = f"{story}\n\nWhat makes this setup so handy on the hobby desk:\n{feat_b}"

    variant_b_body = (
        f"{lead_b}\n\n"
        f"Posted the full build/reveal video on my IG (@cosplaydad3d) — dropped the link in the first comment along with the free 3D print files!"
    )

    variant_b_comment = (
        f"Full reveal & more builds on Instagram (@cosplaydad3d):\n"
        f"{IG_PROFILE_URL}\n\n"
        f"Free 3D Print Files + Bambu .3mf Profile on MakerWorld:\n"
        f"{specs.live_mw_url}\n"
        f"(Tip: If you're on mobile, tap Collect / Save on MakerWorld so it syncs straight to Bambu Studio on your PC!)"
    )

    # --- VARIANT C: Strict "No-Links Allowed" Groups & Reddit Fallback (100% Mod-Safe) ---
    c_spec_summary = f"Printed at {lh_short} layer height, {specs.walls}, {inf_short}, {sup_short} ({fil_short})."
    if note:
        c_spec_summary = f"{note} {c_spec_summary}"

    variant_c_body = (
        f"{story}\n\n"
        f"{c_spec_summary}\n\n"
        f"Uploaded the STL and Bambu .3mf print profile for free on MakerWorld under @CosplayDad3D "
        f"(search '{specs.mw_title}') if anyone wants to grab it!"
    )

    assert_zero_urls("Variant A Post Body", variant_a_body)
    assert_zero_urls("Variant B Post Body", variant_b_body)
    assert_zero_urls("Variant C Post Body", variant_c_body)

    return {
        "variant_a_body": variant_a_body,
        "variant_a_comment": variant_a_comment,
        "variant_b_body": variant_b_body,
        "variant_b_comment": variant_b_comment,
        "variant_c_body": variant_c_body,
    }


def _shade_cell(cell, hex_fill: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hex_fill}"/>')
    tc_pr.append(shd)


def _add_copy_box(doc: docx.Document, label: str, copy_text: str) -> None:
    p_lbl = doc.add_paragraph()
    r_lbl = p_lbl.add_run(label)
    r_lbl.bold = True
    r_lbl.font.color.rgb = RGBColor(24, 119, 242)

    p_start = doc.add_paragraph()
    p_start.add_run("--- START COPY ---").bold = True

    for para_line in copy_text.split("\n\n"):
        doc.add_paragraph(para_line)

    p_end = doc.add_paragraph()
    p_end.add_run("--- END COPY ---").bold = True


def write_facebook_brag_guide_docx(
    out_path: Path,
    specs: ModelSpecs,
    media: CleanMediaSelection,
    copied_files: list[str],
) -> None:
    doc = docx.Document()
    norm = doc.styles["Normal"]
    norm.font.name = "Calibri"
    norm.font.size = Pt(11)

    h1 = doc.add_heading(
        f"{specs.short_id} — Facebook Groups & Reddit Community Brag Guide",
        level=1,
    )
    h1.alignment = WD_ALIGN_PARAGRAPH.LEFT
    h1.runs[0].font.color.rgb = RGBColor(24, 119, 242)

    # Status Banner Box (Stage 1 vs Stage 2 Ready)
    status_tbl = doc.add_table(rows=1, cols=1)
    status_tbl.style = "Table Grid"
    scell = status_tbl.rows[0].cells[0]
    if media.is_stage1:
        _shade_cell(scell, "FFF4E5")
        p_st = scell.paragraphs[0]
        r_st = p_st.add_run("STATUS: STAGE 1 — PENDING REAL PRINT PHOTOS (TWO-STAGE HONESTY RULE)\n")
        r_st.bold = True
        r_st.font.color.rgb = RGBColor(180, 83, 9)
        p_st.add_run(
            "Zero CAD renders, Blender story slides, or annotated infographic cards were copied into this folder "
            "(Facebook group moderators reject commercial graphics and CAD renders!).\n"
            "• Shot List Needed to Unlock Stage 2 Media Slots:\n"
            "  1) 01_FB_Hero_RealPrint.jpg — Clean real-life physical print hero shot (lit up / in-use / studio velvet)\n"
            "  2) 02_FB_Bambu_PEI_BuildPlate.jpg — Raw physical print sitting right on the Bambu Textured PEI plate\n"
            "  3) 03_FB_Context_Or_WIP_Detail.jpg — Second clean real-life angle (open magnetic access, in hand, or tree/desk)\n"
            "  4) 04_FB_Clean_Video.mp4 — Optional text-free 8–15s 360° spin or real-life clip\n"
            f"Once photos land in 07_Real_Print_Photos/ or MakerWorld_Ready/, re-run:\n"
            f"  python scripts/build_facebook_community_ready.py {specs.short_id} --archetype {specs.archetype}"
        )
    else:
        _shade_cell(scell, "ECFDF5")
        p_st = scell.paragraphs[0]
        r_st = p_st.add_run(
            f"STATUS: STAGE 2 READY — {len(copied_files)} CLEAN UN-ANNOTATED REAL-PRINT MEDIA FILES PACKAGED!\n"
        )
        r_st.bold = True
        r_st.font.color.rgb = RGBColor(16, 124, 65)
        p_st.add_run(
            f"Archetype: {specs.archetype} ({specs.sub_flavor})  |  MakerWorld Search Title: \"{specs.mw_title}\"\n"
            f"Live MakerWorld URL: {specs.live_mw_url}\n"
            " Clean Media Ready in This Folder (Zero Text Badges / Zero CAD Renders):\n  • "
            + "\n  • ".join(copied_files)
        )
        if not media.has_true_pei_shot:
            p_tip = scell.add_paragraph()
            r_tip = p_tip.add_run(
                "💡 Pro Tip: Slot 02 currently uses an alternate real-print angle because no dedicated '*PEI*' / '*BuildPlate*' "
                "photo was found. Snapping 1 quick phone shot on the Bambu Textured PEI bed boosts 3D-printing group engagement!"
            )
            r_tip.italic = True

    doc.add_paragraph()

    # --- SECTION 1: SMART TARGET GROUP & SUBREDDIT ROUTING TABLE ---
    doc.add_heading("Section 1 — Smart Target Group & Subreddit Routing Table", level=2)
    doc.add_paragraph(
        f"Auto-classified as '{specs.archetype}' — match each community's rules to the right copy block below:"
    )

    tbl_r = doc.add_table(rows=1, cols=4)
    tbl_r.style = "Table Grid"
    headers = ["Target Group / Subreddit", "Primary Goal", "Link Rule", "Which Copy Block to Paste"]
    for idx, htxt in enumerate(headers):
        c = tbl_r.rows[0].cells[idx]
        _shade_cell(c, "E8F0FE")
        c.text = htxt
        c.paragraphs[0].runs[0].bold = True

    for g_name, g_goal, g_rule, g_block in get_routing_rows(specs.archetype, specs.sub_flavor):
        rc = tbl_r.add_row().cells
        rc[0].text = g_name
        rc[0].paragraphs[0].runs[0].bold = True
        rc[1].text = g_goal
        rc[2].text = g_rule
        rc[3].text = g_block

    doc.add_paragraph()

    # --- SECTION 2: ANTI-THROTTLE POSTING CHECKLIST ---
    doc.add_heading("Section 2 — Anti-Throttle Manual Posting Checklist", level=2)
    checklist = [
        (
            "1. Upload Clean Un-Annotated Media Only: ",
            "Attach 01_FB_Hero_RealPrint.jpg through 03_FB_Context_Or_WIP_Detail.jpg together as a multi-photo post "
            "(make sure 02_FB_Bambu_PEI_BuildPlate.jpg is included—3D printing groups love raw Textured PEI build-plate proof!)"
            + (
                ", OR upload 04_FB_Clean_Video.mp4 natively as a clean text-free video."
                if media.clean_video
                else "."
            ),
        ),
        (
            "2. NEVER Put External URLs in the Main Facebook Post Body: ",
            "Facebook's feed algorithm severely throttles reach on group posts containing external links in the main caption, "
            "and many group auto-mods hold external-link posts in spam queues. All 3 post bodies below are verified 100% URL-free.",
        ),
        (
            "3. Drop the Matched 1ST COMMENT Immediately After Publishing: ",
            "As soon as your post goes live, paste the matched '1ST COMMENT BLOCK' right underneath your own post "
            "(skip the comment link ONLY in strict no-link groups—use Variant C there instead).",
        ),
        (
            "4. Space Group Posts Out Naturally (2–3 Groups Per Day): ",
            "Never rapid-fire paste into 6+ Facebook groups within 60 seconds—that triggers Meta's cross-group spam detector. "
            "Post to 2–3 groups today, reply to comments warmly, and hit the next 2–3 communities tomorrow.",
        ),
    ]
    for k, v in checklist:
        p = doc.add_paragraph(style="List Bullet")
        p.add_run(k).bold = True
        p.add_run(v)

    # --- SECTION 3: THREE READY-TO-PASTE COPY VARIANTS ---
    doc.add_heading("Section 3 — Three Ready-to-Paste Copy Variants (Zero URLs in Post Bodies)", level=2)
    variants = build_copy_variants(specs)

    doc.add_heading("Variant A — Bambu & 3D Printing Groups (Goal: MakerWorld Downloads & Boosts)", level=3)
    _add_copy_box(doc, "VARIANT A — MAIN POST BODY (ZERO URLS!):", variants["variant_a_body"])
    _add_copy_box(doc, "VARIANT A — 1ST COMMENT BLOCK (PASTE RIGHT BELOW YOUR POST):", variants["variant_a_comment"])

    doc.add_heading("Variant B — Cosplay, Prop & Crossover Groups (Goal: @cosplaydad3d IG Follows)", level=3)
    _add_copy_box(doc, "VARIANT B — MAIN POST BODY (ZERO URLS!):", variants["variant_b_body"])
    _add_copy_box(doc, "VARIANT B — 1ST COMMENT BLOCK (IG LINK FIRST + MAKERWORLD SECOND):", variants["variant_b_comment"])

    doc.add_heading("Variant C — Strict 'No-Links Allowed' Groups & Reddit Fallback (100% Mod-Safe)", level=3)
    _add_copy_box(
        doc,
        "VARIANT C — MAIN POST BODY (100% ZERO URLS ANYWHERE — NO 1ST COMMENT LINK NEEDED):",
        variants["variant_c_body"],
    )

    out_path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(out_path)


def build_facebook_ready(
    target: str | Path,
    archetype: str | None = None,
    drive_root: Path | None = None,
) -> dict[str, object]:
    """
    Main entry point (callable from CLI or imported by any `makerworld_ready` build script).
    Builds `<Model_Folder>/Facebook_And_Community_Ready/` and returns a summary dict.
    """
    root = drive_root or find_drive_root()
    model_dir = resolve_model_folder(str(target), drive_root=root)
    fb_dir = model_dir / "Facebook_And_Community_Ready"
    fb_dir.mkdir(parents=True, exist_ok=True)

    # Clear existing files in `Facebook_And_Community_Ready/` so stale images never linger
    for existing in list(fb_dir.iterdir()):
        if existing.is_file():
            existing.unlink()

    specs = extract_model_specs(model_dir, drive_root=root, explicit_archetype=archetype)
    media = select_clean_media(model_dir)

    copied_files: list[str] = []
    if not media.is_stage1:
        slot_plan = [
            (media.hero_photo, "01_FB_Hero_RealPrint.jpg"),
            (media.pei_photo, "02_FB_Bambu_PEI_BuildPlate.jpg"),
            (media.context_photo, "03_FB_Context_Or_WIP_Detail.jpg"),
        ]
        used_sources: set[Path] = set()
        for src, dst_name in slot_plan:
            if src is None or src in used_sources:
                continue
            used_sources.add(src)
            if BANNED_MEDIA_RE.search(src.name):
                raise RuntimeError(f"Blocked annotated/render source from entering FB kit: {src.name}")
            dst_path = fb_dir / dst_name
            if src.suffix.lower() in {".jpg", ".jpeg"}:
                shutil.copy2(src, dst_path)
            else:
                Image.open(src).convert("RGB").save(dst_path, "JPEG", quality=95, optimize=True)
            copied_files.append(dst_name)

        if media.clean_video is not None:
            if BANNED_MEDIA_RE.search(media.clean_video.name):
                raise RuntimeError(f"Blocked annotated video from entering FB kit: {media.clean_video.name}")
            vid_dst = fb_dir / "04_FB_Clean_Video.mp4"
            shutil.copy2(media.clean_video, vid_dst)
            copied_files.append(vid_dst.name)

    docx_path = fb_dir / "00_FACEBOOK_GROUP_BRAG_GUIDE.docx"
    write_facebook_brag_guide_docx(docx_path, specs, media, copied_files)

    return {
        "model_dir": model_dir,
        "fb_dir": fb_dir,
        "docx_path": docx_path,
        "short_id": specs.short_id,
        "mw_title": specs.mw_title,
        "archetype": specs.archetype,
        "sub_flavor": specs.sub_flavor,
        "is_stage1": media.is_stage1,
        "has_true_pei_shot": media.has_true_pei_shot,
        "copied_files": copied_files,
        "live_mw_url": specs.live_mw_url,
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Build <Model_Folder>/Facebook_And_Community_Ready/ clean media + Brag Guide .docx"
    )
    parser.add_argument(
        "model",
        help="Model ID (e.g. MW_19, MW_60, MW_70), folder name, or path under !cosplaydad3d",
    )
    parser.add_argument(
        "--archetype",
        choices=ARCHETYPES,
        default=None,
        help="Optional explicit community routing archetype (auto-detected if omitted)",
    )
    args = parser.parse_args()

    res = build_facebook_ready(args.model, archetype=args.archetype)
    stage_str = "STAGE 1 (PENDING REAL PRINT PHOTOS)" if res["is_stage1"] else "STAGE 2 (COMPLETE)"
    print(f"[OK] Built Facebook_And_Community_Ready/ for {res['model_dir'].name}")
    print(f"     Status    : {stage_str}")
    print(f"     Archetype : {res['archetype']} ({res['sub_flavor']})")
    print(f"     MW Title  : {res['mw_title']}")
    print(f"     Guide Doc : {res['docx_path']}")
    print(f"     Media     : {', '.join(res['copied_files']) if res['copied_files'] else '(None — Stage 1 awaiting real print photos)'}")


if __name__ == "__main__":
    main()
