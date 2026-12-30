"""Pre-Handoff Reality Audit Gate (`cosplaydad.publishing.reality_audit`)
========================================================================
Audits MakerWorld, Cults3D (Nora / VelvetCaliper), and Instagram packages
against the ACTUAL files on disk — never preset names, intentions, or drafts.

CLI:
    cd3d audit <model_folder_or_id> [--platform auto|makerworld|cults3d|instagram|all] [--thumb-out path.png] [--json]

Exit code:
    0 -> ZERO FAILS and ZERO UNVERIFIED (genuinely ready)
    1 -> One or more FAILS or UNVERIFIED items (BLOCKED)
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import xml.etree.ElementTree as ET
import zipfile
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Any, Optional

from PIL import Image, ImageDraw
import trimesh

from cosplaydad.config import find_drive_root
from cosplaydad.publishing.filename_hygiene import check_promoted_filename_hygiene
from cosplaydad.publishing.ip_and_seo import BANNED_IP_TOKENS

# Verified live MakerWorld categories (confirmed on https://makerworld.com/en/3d-models)
VERIFIED_MW_CATEGORIES: set[str] = {
    "props & cosplays > costumes",
    "props & cosplays > masks & helmets",
    "props & cosplays > cosplay weapons",
    "props & cosplays > other props & cosplays",
    "household > decor",
    "household > festivities",
    "household > garden",
    "household > office",
    "household > pets",
    "household > other house models",
    "art > 2d art",
    "art > coin & badges",
    "art > signs & logos",
    "art > sculptures",
    "art > other art models",
    "fashion > bags",
    "fashion > clothes",
    "fashion > earrings",
    "fashion > footwear",
    "fashion > glasses",
    "fashion > jewelry",
    "fashion > rings",
    "fashion > other fashion models",
    "miniatures > architecture",
    "miniatures > other miniatures",
    "toys & games > board games",
    "toys & games > other toys & games",
}

# Printer build volume limits (X, Y, Z mm)
PRINTER_BUILD_VOLUMES: dict[str, tuple[float, float, float]] = {
    "a1 mini": (180.0, 180.0, 180.0),
    "a1": (256.0, 256.0, 256.0),
    "p1s": (256.0, 256.0, 256.0),
    "p1p": (256.0, 256.0, 256.0),
    "p2s": (256.0, 256.0, 256.0),
    "x1c": (256.0, 256.0, 256.0),
    "h2d": (325.0, 320.0, 325.0),
    "h2s": (340.0, 320.0, 340.0),
}

# Brand-waste tags (never waste one of MakerWorld's 10 tag slots unless user requested)
BRAND_WASTE_TAGS: set[str] = {
    "cosplaydad3d",
    "cosplaydad",
    "bambulab",
    "bambu",
    "makerworld",
}

# Franchise / IP terms prohibited in generic titles without explicit user approval
TITLE_FRANCHISE_TOKENS: set[str] = set(BANNED_IP_TOKENS) | {
    "genshin",
    "genshin impact",
    "honkai",
    "wuthering waves",
    "elden ring",
    "zelda",
    "naruto",
    "one piece",
    "fathomless",
    "d&d",
    "valorant",
    "league of legends",
    "hollow knight",
    "silksong",
    "cyberpunk 2077",
    "witcher",
    "half-life",
    "portal",
    "warframe",
    "high-rise invasion",
    "high rise invasion",
}

# VelvetCaliper (Nora) Cults3D firewall forbidden strings (case-insensitive)
NORA_FIREWALL_STRINGS: list[str] = [
    "cosplaydad",
    "cosplaydad3d",
    "makerworld",
    "embercore",
    "foundry",
    "goldilocks",
    "maker's mark",
    "makers mark",
    "mw_",
    "kevin",
    "esp32",
    "hero prop",
    "bambu handy",
]


@dataclass
class AuditRow:
    check: str
    copy_claims: str
    actual_value: str
    status: str  # "PASS", "FAIL", or "UNVERIFIED"
    note: str = ""


@dataclass
class AuditReport:
    package_path: str
    platform: str
    rows: list[AuditRow] = field(default_factory=list)
    fails: list[str] = field(default_factory=list)
    unverified: list[str] = field(default_factory=list)
    thumb_audit_path: Optional[str] = None

    @property
    def verdict(self) -> str:
        if self.fails or self.unverified:
            return "BLOCKED"
        return "READY"

    def add(self, check: str, copy_claims: str, actual_value: str, status: str, note: str = "") -> None:
        self.rows.append(AuditRow(check, copy_claims, actual_value, status, note))
        if status == "FAIL":
            self.fails.append(f"{check}: {note or f'copy={copy_claims!r} vs actual={actual_value!r}'}")
        elif status == "UNVERIFIED":
            self.unverified.append(f"{check}: {note or actual_value}")

    def to_markdown(self) -> str:
        lines = [
            f"### Reality Audit: `{Path(self.package_path).name}` ({self.platform}) — **{self.verdict}**",
            "",
            "| Check | Copy claims | Actual file value | Pass/Fail |",
            "| :--- | :--- | :--- | :---: |",
        ]
        for r in self.rows:
            cc = r.copy_claims.replace("|", "\\|").replace("\n", " ")
            av = r.actual_value.replace("|", "\\|").replace("\n", " ")
            lines.append(f"| {r.check} | {cc} | {av} | **{r.status}** |")
        lines.append("")
        lines.append("**FAILS:**")
        if self.fails:
            for f in self.fails:
                lines.append(f"- {f}")
        else:
            lines.append("- None")
        lines.append("")
        lines.append("**UNVERIFIED:**")
        if self.unverified:
            for u in self.unverified:
                lines.append(f"- {u}")
        else:
            lines.append("- None")
        if self.thumb_audit_path:
            lines.append(f"\n**120px Thumbnail Sheet:** `{self.thumb_audit_path}`")
        return "\n".join(lines)


def _read_docx_text(path: Path) -> str:
    import docx

    d = docx.Document(str(path))
    parts: list[str] = [p.text for p in d.paragraphs if p.text.strip()]
    for tbl in d.tables:
        for row in tbl.rows:
            parts.append(" | ".join(c.text.strip().replace("\n", " ") for c in row.cells))
    return "\n".join(parts)


def _read_pdf_text(path: Path) -> str:
    try:
        import pypdf

        reader = pypdf.PdfReader(str(path))
        return "\n".join((pg.extract_text() or "") for pg in reader.pages)
    except Exception:
        return ""


def parse_3mf_truth(path: Path) -> dict[str, Any]:
    """Extract ground-truth settings, object overrides, plates, and meshes from a .3mf."""
    info: dict[str, Any] = {
        "file": path.name,
        "path": str(path),
        "project_settings": {},
        "objects": [],
        "plates": [],
    }
    with zipfile.ZipFile(path, "r") as z:
        names = set(z.namelist())
        if "Metadata/project_settings.config" in names:
            ps = json.loads(z.read("Metadata/project_settings.config").decode("utf-8", "replace"))
            info["project_settings"] = ps

        # Parse per-object overrides & plates from model_settings.config
        obj_overrides: dict[str, dict[str, Any]] = {}
        if "Metadata/model_settings.config" in names:
            root = ET.fromstring(z.read("Metadata/model_settings.config"))
            for obj_el in root.findall("object"):
                oid = obj_el.attrib.get("id", "")
                meta = {m.attrib["key"]: m.attrib["value"] for m in obj_el.findall("metadata") if "key" in m.attrib}
                face_count = None
                for m in obj_el.findall("metadata"):
                    if "face_count" in m.attrib:
                        face_count = int(m.attrib["face_count"])
                part_files = [
                    pm.attrib["value"]
                    for part in obj_el.findall("part")
                    for pm in part.findall("metadata")
                    if pm.attrib.get("key") == "source_file"
                ]
                obj_overrides[oid] = {
                    "id": oid,
                    "name": meta.get("name", ""),
                    "extruder": int(meta.get("extruder", "1") or "1"),
                    "face_count": face_count,
                    "brim_type": meta.get("brim_type"),
                    "brim_width": meta.get("brim_width"),
                    "enable_support": meta.get("enable_support"),
                    "support_type": meta.get("support_type"),
                    "support_style": meta.get("support_style"),
                    "support_on_build_plate_only": meta.get("support_on_build_plate_only"),
                    "layer_height": meta.get("layer_height"),
                    "wall_loops": meta.get("wall_loops"),
                    "sparse_infill_density": meta.get("sparse_infill_density"),
                    "sparse_infill_pattern": meta.get("sparse_infill_pattern"),
                    "source_files": part_files,
                }
            for pl_el in root.findall("plate"):
                pmeta = {m.attrib["key"]: m.attrib["value"] for m in pl_el.findall("metadata") if "key" in m.attrib}
                insts = [
                    {m.attrib["key"]: m.attrib["value"] for m in mi.findall("metadata") if "key" in m.attrib}
                    for mi in pl_el.findall("model_instance")
                ]
                info["plates"].append({"id": pmeta.get("plater_id", ""), "name": pmeta.get("plater_name", ""), "instances": insts})

        # Measure actual 3D meshes inside 3D/Objects/*.model or 3D/3dmodel.model
        ns = {"m": "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"}
        mesh_stats: list[dict[str, Any]] = []
        for n in sorted(names):
            if n.endswith(".model"):
                tree = ET.fromstring(z.read(n))
                unit = tree.attrib.get("unit", "millimeter")
                for obj in tree.findall(".//m:object", ns):
                    mesh = obj.find("m:mesh", ns)
                    if mesh is None:
                        continue
                    verts = mesh.findall(".//m:vertex", ns)
                    tris = mesh.findall(".//m:triangle", ns)
                    if not verts:
                        continue
                    xs = [float(v.attrib["x"]) for v in verts]
                    ys = [float(v.attrib["y"]) for v in verts]
                    zs = [float(v.attrib["z"]) for v in verts]
                    mesh_stats.append(
                        {
                            "model_file": n,
                            "unit": unit,
                            "verts": len(verts),
                            "tris": len(tris),
                            "bbox_mm": (
                                round(max(xs) - min(xs), 2),
                                round(max(ys) - min(ys), 2),
                                round(max(zs) - min(zs), 2),
                            ),
                        }
                    )
        info["objects"] = list(obj_overrides.values())
        info["meshes"] = mesh_stats

    ps = info["project_settings"]
    # Compute effective settings (per-object overrides take precedence over global project_settings.config!)
    def _effective_setting(key: str, default: str = "?") -> str:
        global_val = str(ps.get(key, default))
        if not info["objects"]:
            return global_val
        eff_vals = []
        for o in info["objects"]:
            v = o.get(key)
            eff_vals.append(str(v) if v is not None else global_val)
        uniq = list(dict.fromkeys(eff_vals))
        return uniq[0] if len(uniq) == 1 else ", ".join(uniq)

    active_brims = [
        (o["brim_type"], o.get("brim_width"))
        for o in info["objects"]
        if o.get("brim_type") and o["brim_type"] != "no_brim"
    ]
    eff_brim_types = [bt for bt, _ in active_brims] or [
        o["brim_type"] for o in info["objects"] if o.get("brim_type")
    ]
    eff_brim_widths = [bw for _, bw in active_brims if bw] or [
        o["brim_width"] for o in info["objects"] if o.get("brim_width")
    ]
    fil_types = ps.get("filament_type", [])
    fil_ids = ps.get("filament_settings_id", [])
    used_extruders = sorted({o["extruder"] for o in info["objects"]}) or [1]
    used_fils = []
    for ex in used_extruders:
        idx = max(0, ex - 1)
        ft = fil_types[idx] if idx < len(fil_types) else "?"
        fid = fil_ids[idx] if idx < len(fil_ids) else "?"
        used_fils.append(f"E{ex}:{ft} ({fid})")

    info["summary"] = {
        "layer_height": _effective_setting("layer_height"),
        "global_layer_height": str(ps.get("layer_height", "?")),
        "initial_layer_print_height": str(ps.get("initial_layer_print_height", "?")),
        "print_settings_id": str(ps.get("print_settings_id", "?")),
        "wall_loops": _effective_setting("wall_loops"),
        "global_wall_loops": str(ps.get("wall_loops", "?")),
        "sparse_infill_density": _effective_setting("sparse_infill_density"),
        "global_sparse_infill_density": str(ps.get("sparse_infill_density", "?")),
        "sparse_infill_pattern": _effective_setting("sparse_infill_pattern"),
        "enable_support": _effective_setting("enable_support", "0"),
        "support_type": _effective_setting("support_type"),
        "support_style": _effective_setting("support_style"),
        "support_on_build_plate_only": _effective_setting("support_on_build_plate_only"),
        "support_top_z_distance": str(ps.get("support_top_z_distance", "?")),
        "global_brim_type": str(ps.get("brim_type", "?")),
        "global_brim_width": str(ps.get("brim_width", "?")),
        "object_brim_type": eff_brim_types[0] if eff_brim_types else None,
        "object_brim_width": eff_brim_widths[0] if eff_brim_widths else None,
        "filament": ", ".join(used_fils),
        "printer_model": str(ps.get("printer_model", "?")),
        "printer_settings_id": str(ps.get("printer_settings_id", "?")),
        "curr_bed_type": str(ps.get("curr_bed_type", "?")),
        "plate_count": len(info["plates"]) or 1,
        "object_list": [f"{o['name']} ({o['face_count']} tris)" for o in info["objects"]],
    }
    return info


def measure_stl(path: Path) -> dict[str, Any]:
    m = trimesh.load(str(path), force="mesh")
    ext = [round(float(x), 2) for x in m.extents]
    units_guess = "meters_WARNING" if max(ext) < 5.0 else "mm"
    header_bytes = path.read_bytes()[:80]
    header_ascii = header_bytes.rstrip(b"\x00").decode("ascii", "ignore").strip()
    return {
        "file": path.name,
        "bbox_mm": tuple(ext),
        "tris": int(len(m.faces)),
        "verts": int(len(m.vertices)),
        "watertight": bool(m.is_watertight),
        "winding_consistent": bool(m.is_winding_consistent),
        "units_guess": units_guess,
        "header_zeroed": all(b == 0 for b in header_bytes),
        "header_text": header_ascii[:60],
    }


def render_120px_thumb_sheet(web_cover: Optional[Path], app_cover: Optional[Path], out_path: Path) -> Path:
    tb = Image.new("RGB", (920, 760), (22, 24, 28))
    td = ImageDraw.Draw(tb)
    td.text((20, 12), "ACTUAL 120px PIXEL THUMBNAILS (top=1:1 native 120px; bottom=3x nearest)", fill=(255, 220, 100))
    if web_cover and web_cover.exists():
        w_im = Image.open(web_cover).convert("RGB").resize((120, 90), Image.Resampling.LANCZOS)
        td.text((20, 42), "Web 4:3 (120x90):", fill=(220, 230, 240))
        tb.paste(w_im, (20, 62))
        td.text((20, 240), "Web 120x90 (3x nearest):", fill=(220, 230, 240))
        tb.paste(w_im.resize((360, 270), Image.Resampling.NEAREST), (20, 260))
    if app_cover and app_cover.exists():
        a_im = Image.open(app_cover).convert("RGB").resize((120, 160), Image.Resampling.LANCZOS)
        td.text((200, 42), "App 3:4 (120x160):", fill=(220, 230, 240))
        tb.paste(a_im, (200, 62))
        td.text((420, 240), "App 120x160 (3x nearest):", fill=(220, 230, 240))
        tb.paste(a_im.resize((360, 480), Image.Resampling.NEAREST), (420, 260))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    tb.save(out_path)
    return out_path


def _extract_tags_from_text(text: str) -> list[str]:
    for pat in [
        r"(?im)^[\-\*\s]*Tags[^:\n]*:\s*`?([^`\n]+)`?",
        r"(?im)^Tags\s*\([^)]*\)\s*:\s*(.+)$",
    ]:
        m = re.search(pat, text)
        if m:
            raw = m.group(1).strip().strip("`")
            return [t.strip() for t in raw.split(",") if t.strip()]
    return []


def _extract_category_from_text(text: str) -> str:
    for pat in [
        r"(?im)^[\-\*\s]*(?:MakerWorld\s+)?Category[^:\n]*:\s*`?([^`\n]+)`?",
    ]:
        m = re.search(pat, text)
        if m:
            return m.group(1).strip().strip("`")
    return ""


def _check_docx_paste_formatting(path: Path) -> tuple[bool, str]:
    """Verify the `--- START COPY ---`..`--- END COPY ---` block uses REAL Word formatting that survives paste."""
    import docx

    d = docx.Document(str(path))
    in_copy = False
    found_markers = False
    bold_headings = 0
    list_items = 0
    blank_spacers = 0
    prose_paras = 0

    for p in d.paragraphs:
        txt = p.text.strip()
        low = txt.lower()
        if "--- start copy ---" in low:
            in_copy = True
            found_markers = True
            continue
        if "--- end copy ---" in low:
            in_copy = False
            continue
        if not in_copy:
            continue
        if not txt:
            blank_spacers += 1
            continue
        sname = (p.style.name or "").lower() if p.style else ""
        has_numpr = p._p.find(".//{http://schemas.openxmlformats.org/wordprocessingml/2006/main}numPr") is not None
        if sname.startswith("heading") or (p.runs and all(r.bold for r in p.runs if r.text.strip())):
            bold_headings += 1
        if "list" in sname or has_numpr:
            list_items += 1
        else:
            prose_paras += 1

    if not found_markers:
        return True, "No START/END COPY block (legacy/minimal doc)"
    issues: list[str] = []
    if bold_headings < 1:
        issues.append("missing bold Word headings")
    if list_items < 2:
        issues.append(f"only {list_items} real Word list items (use List Bullet / List Number, not plain text)")
    if prose_paras >= 2 and blank_spacers < 1:
        issues.append("missing explicit blank spacer paragraphs between sections/paragraphs")
    detail = f"bold_headings={bold_headings}, real_list_items={list_items}, blank_spacers={blank_spacers}"
    return (not issues), (detail if not issues else f"{detail}; {'; '.join(issues)}")


def _has_bom_content(text: str) -> tuple[bool, str]:
    """Verify text contains an explicit BOM section with filament/material gram quantities AND hardware note/count."""
    has_bom_hdr = bool(re.search(r"(?:bill\s+of\s+materials|\bBOM\b)", text, re.I))
    has_grams = bool(re.search(r"~?\d+(?:\.\d+)?\s*(?:g|grams)\b", text, re.I))
    has_hw = bool(
        re.search(r"hardware\s*[:|–\-]\s*none|\bhardware\b[^\n]{0,40}\b(?:none|0\s*pcs|m[2345]|screw|magnet|bolt|insert|led|esp32)", text, re.I)
    )
    missing = []
    if not has_bom_hdr:
        missing.append("BOM header/section")
    if not has_grams:
        missing.append("filament gram quantities")
    if not has_hw:
        missing.append("explicit Hardware: NONE or hardware count")
    return (not missing), ("OK" if not missing else f"missing {', '.join(missing)}")


def audit_makerworld_package(
    pkg_dir: Path,
    thumb_out: Optional[Path] = None,
    drive_root: Optional[Path] = None,
) -> AuditReport:
    report = AuditReport(package_path=str(pkg_dir), platform="MakerWorld")
    mwr = pkg_dir / "MakerWorld_Ready"
    if not mwr.exists():
        report.add("MakerWorld_Ready folder", "Expected", "MISSING", "FAIL", "MakerWorld_Ready/ does not exist")
        return report

    # Gather copy texts
    copy_sources: dict[str, str] = {}
    ml_path = pkg_dir / "MODEL_LISTING.md"
    if ml_path.exists():
        copy_sources["MODEL_LISTING.md"] = ml_path.read_text("utf-8", "replace")
    mw_docx = mwr / "00_MAKERWORLD_UPLOAD_ANSWERS.docx"
    if mw_docx.exists():
        copy_sources["00_MAKERWORLD_UPLOAD_ANSWERS.docx"] = _read_docx_text(mw_docx)
    fb_docx = pkg_dir / "Facebook_And_Community_Ready/00_FACEBOOK_GROUP_BRAG_GUIDE.docx"
    if fb_docx.exists():
        copy_sources["00_FACEBOOK_GROUP_BRAG_GUIDE.docx"] = _read_docx_text(fb_docx)
    ig_docx = pkg_dir / "Instagram_Ready/00_INSTAGRAM_POST_AND_AD_INSTRUCTIONS.docx"
    if ig_docx.exists():
        copy_sources["00_INSTAGRAM_POST_AND_AD_INSTRUCTIONS.docx"] = _read_docx_text(ig_docx)
    for pdf in sorted(mwr.glob("*.pdf")):
        pt = _read_pdf_text(pdf)
        if pt.strip():
            copy_sources[pdf.name] = pt

    all_copy = "\n\n".join(copy_sources.values())
    mw_core_copy = "\n\n".join(
        copy_sources.get(k, "") for k in ("00_MAKERWORLD_UPLOAD_ANSWERS.docx", "MODEL_LISTING.md")
    )

    # 1. 3MF TRUTH
    tmfs = sorted(mwr.glob("*.3mf"))
    if not tmfs:
        report.add("3MF file", "Expected in MakerWorld_Ready/", "NONE FOUND", "FAIL", "No .3mf in MakerWorld_Ready/")
        s3mf = None
    else:
        tinfo = parse_3mf_truth(tmfs[0])
        s3mf = tinfo["summary"]
        lh = s3mf["layer_height"]
        preset = s3mf["print_settings_id"]
        # Check layer height in copy (must cite actual lh, and must not contradict with wrong layer height unless citing preset override!)
        lh_matches = sorted(set(re.findall(r"(?<!\d)(0\.(?:08|10|12|16|20|24|28))\s*mm\s*(?:layer|layers)?", mw_core_copy, re.I)))
        # Exclude initial_layer_print_height and top Z distance mentions cleanly by checking specific layer-height context
        lh_claims = sorted(
            set(
                re.findall(
                    r"(?:layer\s*height[^0-9\n]{0,20}|(?<!initial )(?<!first )(?<!z-distance )(?<!distance ))(0\.(?:08|10|12|16|20|24|28))\s*mm\s+layer",
                    all_copy,
                    re.I,
                )
            )
        )
        lh_val_f = float(lh) if lh != "?" else -1.0
        lh_str_2 = f"{lh_val_f:.2f}" if lh_val_f > 0 else lh
        has_real_lh = lh_str_2 in mw_core_copy or lh in mw_core_copy
        bad_lh = [x for x in lh_claims if abs(float(x) - lh_val_f) > 1e-4]
        lh_status = "PASS" if (has_real_lh and not bad_lh) else "FAIL"
        report.add(
            "Layer height",
            f"claims={lh_claims or ['not stated']}",
            f"{lh_str_2} mm (init {s3mf['initial_layer_print_height']} mm; preset={preset})",
            lh_status,
            "" if lh_status == "PASS" else f"Copy must match actual 3MF layer_height={lh_str_2} mm (not preset name)",
        )

        # Walls (supports single-plate and multi-plate per-object wall overrides as exact set match)
        wall_claims = sorted(set(re.findall(r"(\d+)\s*(?:wall\s*loops?|walls?)", all_copy, re.I)))
        wall_expected = {x.strip() for x in s3mf["wall_loops"].split(",") if x.strip()}
        wall_ok = bool(wall_claims) and (set(wall_claims) == wall_expected)
        report.add(
            "Walls",
            ", ".join(wall_claims) or "not stated",
            f"{s3mf['wall_loops']} wall loops",
            "PASS" if wall_ok else "FAIL",
            "" if wall_ok else f"Copy walls {wall_claims} != 3MF wall_loops={s3mf['wall_loops']}",
        )

        # Infill % (supports single-plate and multi-plate per-object infill overrides as exact set match)
        inf_claims = sorted(set(re.findall(r"(\d+(?:\s*[–\-]\s*\d+)?%)\s*(?:aligned[\s\-]*rectilinear|gyroid|grid|cubic|rectilinear|adaptive\s+cubic|lightning|honeycomb|infill)", all_copy, re.I)))
        inf_expected = {x.strip() for x in s3mf["sparse_infill_density"].split(",") if x.strip()}
        inf_ok = bool(inf_claims) and ({c.strip() for c in inf_claims} == inf_expected)
        report.add(
            "Infill %",
            ", ".join(inf_claims) or "not stated",
            s3mf["sparse_infill_density"],
            "PASS" if inf_ok else "FAIL",
            "" if inf_ok else f"Copy infill {inf_claims} != exact 3MF {s3mf['sparse_infill_density']}",
        )

        # Infill pattern (match only in infill context so words like "Instagram profile grid" don't false-positive)
        pat_actual = s3mf["sparse_infill_pattern"].lower()
        pat_actual_norm = pat_actual.replace(" ", "").replace("-", "")
        pat_claims_raw = sorted(
            set(
                m.lower()
                for m in re.findall(
                    r"(?:\d+%\s*(aligned[\s\-]*rectilinear|gyroid|grid|cubic|rectilinear|adaptive cubic|lightning|honeycomb)\b|\b(aligned[\s\-]*rectilinear|gyroid|grid|cubic|rectilinear|adaptive cubic|lightning|honeycomb)\s+infill\b)",
                    all_copy,
                    re.I,
                )
                for m in (m if isinstance(m, tuple) else (m,))
                if m
            )
        )
        pat_claims_norm = [p.replace(" ", "").replace("-", "") for p in pat_claims_raw]
        is_zero_infill = s3mf["sparse_infill_density"].strip() in ("0%", "0")
        if is_zero_infill:
            pat_ok = len(pat_claims_norm) == 0
            report.add(
                "Infill pattern",
                ", ".join(pat_claims_raw) or "none (0% infill)",
                f"n/a (0% infill; global pattern={pat_actual})",
                "PASS" if pat_ok else "FAIL",
                "" if pat_ok else f"0% infill profile should not claim infill pattern {pat_claims_raw}",
            )
        else:
            pat_ok = (pat_actual_norm in pat_claims_norm) and all(p == pat_actual_norm for p in pat_claims_norm)
            report.add(
                "Infill pattern",
                ", ".join(pat_claims_raw) or "not stated",
                pat_actual,
                "PASS" if pat_ok else "FAIL",
                "" if pat_ok else f"Copy pattern {pat_claims_raw} != 3MF {pat_actual}",
            )

        # Support type/style (enabled if ANY object/plate enables supports)
        sup_vals = {x.strip() for x in s3mf["enable_support"].split(",") if x.strip()}
        sup_en = "1" in sup_vals
        sup_style = s3mf["support_style"].lower()
        sup_type = s3mf["support_type"]
        sup_top_z = s3mf["support_top_z_distance"]
        low_all = all_copy.lower()
        if sup_en:
            bad_organic = ("organic" in low_all) and ("organic" not in sup_style)
            bad_hybrid = ("hybrid" in low_all) and ("hybrid" not in sup_style)
            bad_supfree = ("support-free" in low_all and "strap" not in low_all.split("support-free")[0][-40:])
            style_mentioned = (
                ("hybrid" in low_all and "hybrid" in sup_style)
                or ("organic" in low_all and "organic" in sup_style)
                or ("slim" in low_all and "slim" in sup_style)
                or ("strong" in low_all and "strong" in sup_style)
                or (sup_style == "default" and "tree" in low_all)
            )
            sup_ok = style_mentioned and not bad_organic and not bad_hybrid
            sup_claim_desc = "organic tree" if "organic" in low_all else ("tree hybrid" if "hybrid" in low_all else "unspecified")
            report.add(
                "Support type/style",
                sup_claim_desc,
                f"enable={s3mf['enable_support']}, type={sup_type}, style={sup_style}, top_z={sup_top_z} mm",
                "PASS" if sup_ok else "FAIL",
                "" if sup_ok else f"Copy says {sup_claim_desc!r} but 3MF is style={sup_style!r} (type={sup_type})",
            )
        else:
            report.add(
                "Support type/style",
                "support-free" if "support-free" in low_all or "no support" in low_all else "mentions supports",
                "enable_support=0 (disabled)",
                "PASS" if "tree support" not in low_all else "FAIL",
            )

        # Build-plate-only
        bpo = s3mf["support_on_build_plate_only"] == "1"
        bpo_claimed = "build plate only" in low_all or "build-plate-only" in low_all or "plate only" in low_all
        bpo_ok = (bpo == bpo_claimed) if sup_en else True
        report.add(
            "Build-plate-only",
            "ON" if bpo_claimed else "OFF/omitted",
            "ON (1)" if bpo else "OFF (0)",
            "PASS" if bpo_ok else "FAIL",
            "" if bpo_ok else "Build-plate-only mismatch between copy and 3MF",
        )

        # Brim (check BOTH global and per-object override!)
        eff_bt = s3mf["object_brim_type"] or s3mf["global_brim_type"]
        eff_bw = s3mf["object_brim_width"] or s3mf["global_brim_width"]
        brim_actual = f"effective={eff_bt} {eff_bw} mm (global={s3mf['global_brim_type']} {s3mf['global_brim_width']} mm)"
        brim_nums = sorted(set(re.findall(r"(\d+(?:\.\d+)?)\s*mm\s*(?:outer\s*(?:&|and|/)\s*inner|inner\s*(?:&|and|/)\s*outer|outer|inner)?\s*brim", all_copy, re.I)))
        if eff_bt == "no_brim":
            brim_ok = len(brim_nums) == 0
        else:
            brim_ok = (str(eff_bw) in brim_nums) and all(float(x) == float(eff_bw) for x in brim_nums)
        report.add(
            "Brim",
            ", ".join(f"{b} mm" for b in brim_nums) or "omitted",
            brim_actual,
            "PASS" if brim_ok else "FAIL",
            "" if brim_ok else f"Copy brim claims {brim_nums} != effective 3MF brim {eff_bt} {eff_bw} mm",
        )

        # Filament
        fil_actual = s3mf["filament"]
        fil_types_used = set(re.findall(r"E\d+:([A-Z0-9]+)", fil_actual))
        fil_ok = all(ft.lower() in low_all for ft in fil_types_used)
        report.add(
            "Filament",
            "mentions " + ", ".join(sorted(fil_types_used)) if fil_ok else "missing/mismatch",
            fil_actual,
            "PASS" if fil_ok else "FAIL",
            "" if fil_ok else f"Copy must include actual 3MF filament {fil_actual}",
        )

        # Printer & object/plate count
        pr_model = s3mf["printer_model"]
        pr_short = pr_model.replace("Bambu Lab ", "").strip()
        pr_ok = pr_short.lower() in low_all
        report.add(
            "Printer",
            f"mentions {pr_short}" if pr_ok else f"missing {pr_short}",
            f"{s3mf['printer_settings_id']} | {s3mf['plate_count']} plate(s) | {s3mf['object_list']}",
            "PASS" if pr_ok else "FAIL",
            "" if pr_ok else f"Copy missing saved 3MF printer {pr_model}",
        )

    # 2. STL GEOMETRY & PRINTER-FIT ARITHMETIC
    stls = sorted(mwr.glob("*.stl"))
    stl_stats = [measure_stl(s) for s in stls]
    max_z = max((st["bbox_mm"][2] for st in stl_stats), default=0.0)
    non_wt = [st["file"] for st in stl_stats if not st["watertight"]]
    bad_units = [st["file"] for st in stl_stats if st["units_guess"] != "mm"]

    # Check A1 Mini scale math claims in copy (within the same clause, not crossing ; or .)
    math_fails: list[str] = []
    for clause in re.split(r"[;.\n]+", all_copy):
        if not re.search(r"a1\s*mini", clause, re.I):
            continue
        for m_pct in re.finditer(r"(\d{2,3})\s*%", clause):
            pct = float(m_pct.group(1))
            scaled_z = max_z * (pct / 100.0)
            if scaled_z > 180.0 + 0.01:
                math_fails.append(f"A1 Mini claim {pct:.0f}%: {max_z:.2f} mm x {pct/100:.2f} = {scaled_z:.2f} mm > 180.0 mm!")

    # Verify 3MF object face counts match STLs
    obj_match_fails: list[str] = []
    if tmfs and stl_stats:
        stl_by_tris = {st["tris"]: st["file"] for st in stl_stats}
        for obj in tinfo["objects"]:
            fc = obj.get("face_count")
            if fc and fc not in stl_by_tris:
                obj_match_fails.append(f"3MF object {obj['name']} ({fc} tris) does not match any STL in MakerWorld_Ready/")

    dim_summary = "; ".join(
        f"{st['file']}: {st['bbox_mm'][0]}x{st['bbox_mm'][1]}x{st['bbox_mm'][2]} mm (wt={st['watertight']}, {st['units_guess']})"
        for st in stl_stats
    )
    dim_ok = bool(stl_stats) and not non_wt and not bad_units and not math_fails and not obj_match_fails
    dim_note = "; ".join(
        ([f"non-watertight: {non_wt}"] if non_wt else [])
        + ([f"unit error: {bad_units}"] if bad_units else [])
        + math_fails
        + obj_match_fails
    )
    report.add(
        "Model dimensions",
        "fits claims checked by arithmetic",
        dim_summary or "NO STLs IN MakerWorld_Ready/",
        "PASS" if dim_ok else "FAIL",
        dim_note,
    )

    tri_summary = "; ".join(f"{st['file']}={st['tris']:,}" for st in stl_stats)
    report.add("Triangle count", "checked against 3MF & STLs", tri_summary or "NONE", "PASS" if (stl_stats and not obj_match_fails) else "FAIL")

    # 3. TAG COUNT
    tags_docx = _extract_tags_from_text(copy_sources.get("00_MAKERWORLD_UPLOAD_ANSWERS.docx", ""))
    tags_md = _extract_tags_from_text(copy_sources.get("MODEL_LISTING.md", ""))
    tags = tags_docx or tags_md
    dups = [t for t in tags if [x.lower() for x in tags].count(t.lower()) > 1]
    brand_hits = [t for t in tags if t.lower() in BRAND_WASTE_TAGS]
    ip_hits = [t for t in tags if t.lower() in BANNED_IP_TOKENS]
    tag_mismatch = bool(tags_docx and tags_md and [t.lower() for t in tags_docx] != [t.lower() for t in tags_md])
    tag_ok = (len(tags) == 10) and not dups and not brand_hits and not ip_hits and not tag_mismatch
    tag_notes = []
    if len(tags) != 10:
        tag_notes.append(f"Found {len(tags)} tags (must be exactly 10)")
    if dups:
        tag_notes.append(f"duplicates={dups}")
    if brand_hits:
        tag_notes.append(f"brand-waste tags={brand_hits}")
    if ip_hits:
        tag_notes.append(f"banned IP tags={ip_hits}")
    if tag_mismatch:
        tag_notes.append("MODEL_LISTING.md tags != Upload DOCX tags")
    report.add("Tag count", f"{len(tags)} tags", f"{len(tags)}/10 ({', '.join(tags)})", "PASS" if tag_ok else "FAIL", "; ".join(tag_notes))

    # 4. CATEGORY
    cat_docx = _extract_category_from_text(copy_sources.get("00_MAKERWORLD_UPLOAD_ANSWERS.docx", ""))
    cat_md = _extract_category_from_text(copy_sources.get("MODEL_LISTING.md", ""))
    cat_ok = (
        bool(cat_docx)
        and cat_docx.lower() in VERIFIED_MW_CATEGORIES
        and (not cat_md or cat_md.lower() == cat_docx.lower())
    )
    cat_note = ""
    if not cat_ok:
        cat_note = f"DOCX={cat_docx!r}, MD={cat_md!r} must match verified live MakerWorld category"
    report.add("Category", cat_docx or "missing", f"Verified whitelist match={cat_docx.lower() in VERIFIED_MW_CATEGORIES}", "PASS" if cat_ok else "FAIL", cat_note)

    # 5. COVERS & 120px THUMBNAIL & REAL PHOTOS
    web_cov = next(iter(sorted(mwr.glob("01_Cover_Web*.jpg"))), None)
    app_cov = next(iter(sorted(mwr.glob("02_Cover_App*.jpg"))), None)
    w_dim = Image.open(web_cov).size if web_cov else None
    a_dim = Image.open(app_cov).size if app_cov else None
    cov_ok = (w_dim == (2400, 1800)) and (a_dim == (1800, 2400))
    report.add(
        "Cover dimensions",
        "2400x1800 web, 1800x2400 app",
        f"web={w_dim}, app={a_dim}",
        "PASS" if cov_ok else "FAIL",
        "" if cov_ok else "Covers must be exact 2400x1800 (web) and 1800x2400 (app)",
    )

    if thumb_out is None:
        thumb_out = pkg_dir / "_audit_120px_thumbs.png"
    if web_cov or app_cov:
        render_120px_thumb_sheet(web_cov, app_cov, thumb_out)
        report.thumb_audit_path = str(thumb_out)
    report.add(
        "Thumbnail readable",
        "Hero product fills 75-85% of frame height (unclipped) + 120px legible title & sculpt silhouette",
        f"Rendered 120px sheet -> {thumb_out.name} (requires direct visual read_file inspection)",
        "UNVERIFIED",
        "Visually inspect the rendered 120px thumbnail sheet and confirm hero fills 75-85% of frame height unclipped and main silhouette/crest detail is clearly readable",
    )

    real_photos = sorted(
        p for p in mwr.iterdir() if p.is_file() and re.match(r"^0[345][a-z]?_RealLife_", p.name, re.I)
    )
    rp_dims = [f"{p.name} ({Image.open(p).size[0]}x{Image.open(p).size[1]})" for p in real_photos]
    if len(real_photos) < 4:
        report.add(
            "Real photo angles",
            "4-5 real upright photos spanning >= 3 distinct angles/orientations (build-plate & raw un-posed auto-count; no duplicate orientations)",
            f"Only {len(real_photos)} found: {rp_dims}",
            "FAIL",
            "Need 4-5 real-life photos spanning >= 3 genuinely distinct angles (prompt user for more angles if short; lower-quality distinct angle beats a duplicate orientation)",
        )
    else:
        report.add(
            "Real photo angles",
            "4-5 real upright photos spanning >= 3 distinct angles/orientations + >= 1 off-plate context + complete state",
            f"{len(real_photos)} files on disk ({', '.join(p.name for p in real_photos)}) — requires visual check for upright, >=3 non-duplicate angles/orientations (build-plate & raw un-posed auto-count), off-plate context, and complete state",
            "UNVERIFIED",
            "Visually inspect real photos for: upright orientation, >=3 genuinely distinct camera angles/orientations (no same-orientation dupes; build-plate & raw un-posed auto-count; prompt user if short!), >=1 off-plate real-world context shot, complete assembled/strapped state",
        )

    # 6. AIGC & EXCLUSIVE PROGRAM CHECK (Standing Kevin Dec 26 Ruling: Exclusive OFF ALWAYS!)
    has_tripo = any(pkg_dir.glob("03_Tripo*")) or any("tripo" in p.name.lower() or "meshy" in p.name.lower() for p in pkg_dir.iterdir())
    aigc_yes_in_copy = bool(re.search(r"AIGC\s*=\s*YES", mw_core_copy, re.I))
    aigc_no_in_copy = bool(re.search(r"AIGC\s*=\s*NO", mw_core_copy, re.I))
    excl_off_in_copy = bool(re.search(r"EXCLUSIVE[^:\n]*=\s*OFF", mw_core_copy, re.I))
    excl_on_in_copy = bool(re.search(r"EXCLUSIVE[^:\n]*=\s*(?:ON|YES|ELIGIBLE)", mw_core_copy, re.I))
    aigc_ok = (
        (aigc_yes_in_copy and excl_off_in_copy and not excl_on_in_copy)
        if has_tripo
        else (excl_off_in_copy and not excl_on_in_copy)
    )
    report.add(
        "AIGC",
        f"AIGC=YES:{aigc_yes_in_copy}/NO:{aigc_no_in_copy}, Exclusive=OFF:{excl_off_in_copy}/ON:{excl_on_in_copy}",
        f"Tripo/AI raw folder present={has_tripo}",
        "PASS" if aigc_ok else "FAIL",
        "" if aigc_ok else (
            "MakerWorld Exclusive MUST be OFF always (Kevin Dec 26 standing rule); "
            "Tripo/Meshy base sculpts also require AIGC=YES"
        ),
    )

    # Extract title options from Upload DOCX
    titles = re.findall(r"Option\s*\d+\s*\[\d+/50[^\]]*\]\s*:\s*(.+)", copy_sources.get("00_MAKERWORLD_UPLOAD_ANSWERS.docx", ""))
    title_fails = []
    for t in titles:
        t_clean = t.strip()
        if len(t_clean) > 50:
            title_fails.append(f"Title >50 chars ({len(t_clean)}): {t_clean}")
        for tok in TITLE_FRANCHISE_TOKENS:
            if re.search(rf"(?<![a-z0-9]){re.escape(tok)}(?![a-z0-9])", t_clean, re.I):
                title_fails.append(f"Franchise token {tok!r} in title: {t_clean}")
    # Also check banned IP tokens across all copy
    copy_ip_fails = []
    for tok in BANNED_IP_TOKENS:
        if re.search(rf"(?<![a-z0-9]){re.escape(tok)}(?![a-z0-9])", all_copy, re.I):
            copy_ip_fails.append(tok)
    tf_ok = bool(titles) and not title_fails and not copy_ip_fails
    report.add(
        "Title franchise check",
        f"{len(titles)} title option(s)",
        "Clean generic <=50 chars" if tf_ok else f"Issues: {title_fails + [f'banned_ip_in_copy={copy_ip_fails}'] if copy_ip_fails else title_fails}",
        "PASS" if tf_ok else "FAIL",
        "; ".join(title_fails + ([f"Banned IP tokens in copy: {copy_ip_fails}"] if copy_ip_fails else [])),
    )

    # 6B. GRIMDAD SUB-BRAND GATE FOR MW_5XX TABLETOP TERRAIN PACKS (Kevin Dec 27 Locked Rule)
    if re.search(r"(?:^|_)MW_5\d\d[A-Z]?(?:_|$)", pkg_dir.name, re.I):
        gd_fails: list[str] = []
        if not titles or not any(t.strip().lower().endswith("| grimdad") for t in titles):
            gd_fails.append("Primary title must end with '| GrimDad' (<=50 chars)")
        if not any(t.lower() == "grimdad" for t in tags):
            gd_fails.append("Missing required 'grimdad' tag in 10-tag list")
        report.add(
            "GrimDad sub-brand (MW_5XX)",
            "Title ends with '| GrimDad' + 'grimdad' tag included (approved 8.8% bottom-left lockup)",
            "Compliant" if not gd_fails else "; ".join(gd_fails),
            "PASS" if not gd_fails else "FAIL",
            "; ".join(gd_fails),
        )

    # 7. CROSS-FILE CONSISTENCY SWEEP (garbled strings, Flinn/Flins mix, filename refs)
    cross_fails = []
    if re.search(r"layers\s*\|[^\n]{0,40}layers", all_copy, re.I):
        cross_fails.append("Garbled duplicated 'layers | ... layers' string in copy")
    if re.search(r"\bflinn\b", all_copy, re.I) and re.search(r"\bflins\b", all_copy, re.I):
        cross_fails.append("Mixed spelling 'Flinn' and 'Flins' in same package")
    # Check that FB filenames mentioned in FB docx exist on disk
    fbr = pkg_dir / "Facebook_And_Community_Ready"
    if fbr.exists() and "00_FACEBOOK_GROUP_BRAG_GUIDE.docx" in copy_sources:
        for fn in set(re.findall(r"(0\d_FB_[A-Za-z0-9_]+\.(?:jpg|png|mp4))", copy_sources["00_FACEBOOK_GROUP_BRAG_GUIDE.docx"])):
            if not (fbr / fn).exists():
                cross_fails.append(f"FB docx references missing file: {fn}")
    if cross_fails:
        report.add("Cross-file consistency", "Zero contradictions", "; ".join(cross_fails), "FAIL", "; ".join(cross_fails))

    # 7B. MANDATORY BILL OF MATERIALS (BOM) & PASTE-SURVIVING WORD FORMATTING
    bom_fails: list[str] = []
    if "00_MAKERWORLD_UPLOAD_ANSWERS.docx" in copy_sources:
        ok_b, note_b = _has_bom_content(copy_sources["00_MAKERWORLD_UPLOAD_ANSWERS.docx"])
        if not ok_b:
            bom_fails.append(f"Upload DOCX BOM: {note_b}")
    if "MODEL_LISTING.md" in copy_sources:
        ok_m, note_m = _has_bom_content(copy_sources["MODEL_LISTING.md"])
        if not ok_m:
            bom_fails.append(f"MODEL_LISTING.md BOM: {note_m}")
    report.add(
        "Bill of Materials (BOM)",
        "BOM table in Upload DOCX & MODEL_LISTING.md (filaments in grams + Hardware: NONE or counts)",
        "Present in both files" if not bom_fails else "; ".join(bom_fails),
        "PASS" if not bom_fails else "FAIL",
        "; ".join(bom_fails),
    )

    if mw_docx.exists():
        fmt_ok, fmt_detail = _check_docx_paste_formatting(mw_docx)
        report.add(
            "Rich-text paste format",
            "Real Word bold headings, blank lines, real bullet/numbered lists inside START/END COPY",
            fmt_detail,
            "PASS" if fmt_ok else "FAIL",
            "" if fmt_ok else fmt_detail,
        )

    # 7C. PROMOTED FILENAME HYGIENE GATE (Kevin Dec 30 Rule — blocks leaked R&D prefixes & stale umbrellas)
    fn_issues = check_promoted_filename_hygiene(pkg_dir)
    report.add(
        "Promoted filename hygiene",
        "Zero leaked R&D lab codes (V2_XX, E0X, KXX, PathA, Cycle/Wave), no wrong MW_XXX code, no dead umbrella folder",
        "Clean" if not fn_issues else "; ".join(fn_issues),
        "PASS" if not fn_issues else "FAIL",
        "; ".join(fn_issues),
    )

    # 8. DUPLICATE CHECK (local trackers + note live MakerWorld profile verification)
    droot = drive_root or find_drive_root()
    live_links_path = droot / "08_Instagram_Advertising_And_MakerWorld_Funnel/live_makerworld_links.json"
    dup_hit = None
    if live_links_path.exists():
        raw_ll = live_links_path.read_text("utf-8", "replace")
        if pkg_dir.name in raw_ll:
            dup_hit = f"Found {pkg_dir.name} in live_makerworld_links.json"
    if dup_hit:
        report.add("Duplicate check", "Not yet published", dup_hit, "FAIL", dup_hit)
    else:
        report.add(
            "Duplicate check",
            "Not published or verifying",
            "Not in local live_makerworld_links.json (MUST ALSO verify live @CosplayDad3D profile)",
            "UNVERIFIED",
            "Confirm on live https://makerworld.com/en/@CosplayDad3D that this model is not already posted or verifying",
        )

    return report


def audit_instagram_package(pkg_dir: Path) -> AuditReport:
    igr = pkg_dir / "Instagram_Ready" if (pkg_dir / "Instagram_Ready").is_dir() else pkg_dir
    report = AuditReport(package_path=str(igr), platform="Instagram")
    if not igr.exists():
        report.add("Instagram_Ready folder", "Expected", "MISSING", "FAIL")
        return report

    imgs = sorted(p for p in igr.iterdir() if p.is_file() and p.suffix.lower() in (".jpg", ".jpeg", ".png"))
    bad_ratio = []
    for p in imgs:
        w, h = Image.open(p).size
        ratio = w / h if h else 0.0
        if abs(ratio - 0.75) > 0.006:
            bad_ratio.append(f"{p.name} ({w}x{h}, ratio={ratio:.4f} != 3:4 0.7500)")
    report.add(
        "Instagram 3:4 carousel ratio",
        "All slides 3:4 vertical (never 1:1 square or 4:5)",
        f"{len(imgs)} slides checked" + (f"; BAD: {bad_ratio}" if bad_ratio else " (all exact 3:4)"),
        "PASS" if (imgs and not bad_ratio) else "FAIL",
        "; ".join(bad_ratio),
    )

    # Check duplicate numeric prefixes (e.g. two 02_ files)
    prefixes: dict[str, list[str]] = {}
    for p in imgs:
        m = re.match(r"^(\d{2})_", p.name)
        if m:
            prefixes.setdefault(m.group(1), []).append(p.name)
    dup_pref = {k: v for k, v in prefixes.items() if len(v) > 1}
    report.add(
        "Slide numbering",
        "Unique sequential 01..NN",
        f"duplicates={dup_pref}" if dup_pref else f"clean ({len(imgs)} unique slides)",
        "PASS" if not dup_pref else "FAIL",
        f"Duplicate slide numbers: {dup_pref}" if dup_pref else "",
    )

    ig_docx = igr / "00_INSTAGRAM_POST_AND_AD_INSTRUCTIONS.docx"
    if ig_docx.exists():
        txt = _read_docx_text(ig_docx)
        ip_hits = [tok for tok in BANNED_IP_TOKENS if re.search(rf"(?<![a-z0-9]){re.escape(tok)}(?![a-z0-9])", txt, re.I)]
        missing_refs = [fn for fn in set(re.findall(r"(0\d_IG_[A-Za-z0-9_]+\.(?:jpg|png|mp4))", txt)) if not (igr / fn).exists()]
        ok = not ip_hits and not missing_refs
        report.add(
            "IG instructions & IP check",
            "Valid filenames, zero banned IP tokens",
            f"ip_hits={ip_hits}, missing_refs={missing_refs}",
            "PASS" if ok else "FAIL",
        )
    return report


def audit_cults3d_package(pkg_dir: Path) -> AuditReport:
    report = AuditReport(package_path=str(pkg_dir), platform="Cults3D (Nora / VelvetCaliper)")
    # 1. Square 1600x1600 gallery check + zero EXIF metadata
    imgs = sorted(p for p in pkg_dir.rglob("*") if p.is_file() and p.suffix.lower() in (".jpg", ".jpeg", ".png"))
    bad_sq = []
    exif_leaks = []
    for p in imgs:
        with Image.open(p) as im:
            if im.size != (1600, 1600):
                bad_sq.append(f"{p.name} ({im.size[0]}x{im.size[1]})")
            if im.getexif():
                exif_leaks.append(p.name)
    report.add(
        "Cults3D 1600x1600 square galleries",
        "All gallery images exact 1600x1600, EXIF stripped",
        f"{len(imgs)} images; bad_size={bad_sq}; exif_leaks={exif_leaks}",
        "PASS" if (imgs and not bad_sq and not exif_leaks) else "FAIL",
    )

    # 2. Nora copy: zero em/en dashes + zero firewall strings
    text_files = sorted(p for p in pkg_dir.rglob("*") if p.is_file() and p.suffix.lower() in (".txt", ".md", ".docx"))
    dash_hits = []
    fw_hits = []
    all_txt = []
    for tf in text_files:
        txt = _read_docx_text(tf) if tf.suffix.lower() == ".docx" else tf.read_text("utf-8", "replace")
        all_txt.append(txt)
        if "\u2014" in txt or "\u2013" in txt:
            dash_hits.append(tf.name)
        for fw in NORA_FIREWALL_STRINGS:
            if fw in txt.lower():
                fw_hits.append(f"{tf.name}:{fw}")
    for p in pkg_dir.rglob("*"):
        for fw in NORA_FIREWALL_STRINGS:
            if fw in p.name.lower():
                fw_hits.append(f"filename:{p.name}:{fw}")
    report.add(
        "Nora zero em/en dashes",
        "Zero '—' or '–' in copy",
        f"hits={dash_hits}" if dash_hits else "0 em/en dashes",
        "PASS" if not dash_hits else "FAIL",
    )
    report.add(
        "VelvetCaliper firewall strings",
        "Zero CosplayDad/MakerWorld/MW_/Kevin strings",
        f"leaks={fw_hits}" if fw_hits else "0 leaks",
        "PASS" if not fw_hits else "FAIL",
    )

    # 3. Zip contents, STL count, binary STL 80-byte zeroed headers, and price/file count match
    zips = sorted(pkg_dir.glob("*.zip"))
    if not zips:
        report.add("Cults3D zip contents", "Zip archive present", "NO .zip FOUND", "FAIL")
    else:
        zp = zips[0]
        header_leaks = []
        zip_fw_leaks = []
        stl_count = 0
        with zipfile.ZipFile(zp, "r") as z:
            for member in z.namelist():
                for fw in NORA_FIREWALL_STRINGS:
                    if fw in member.lower():
                        zip_fw_leaks.append(f"{member}:{fw}")
                if member.lower().endswith(".stl"):
                    stl_count += 1
                    hdr = z.read(member)[:80]
                    if any(b != 0 for b in hdr):
                        header_leaks.append(member)
        joined = "\n".join(all_txt)
        claimed_counts = sorted(set(int(x) for x in re.findall(r"(\d+)\s*(?:watertight\s*)?(?:stl|stls|parts|files)", joined, re.I)))
        count_ok = (not claimed_counts) or (stl_count in claimed_counts)
        has_price = bool(re.search(r"\$\s*\d+(?:\.\d{2})?", joined))
        ok = (stl_count > 0) and not header_leaks and not zip_fw_leaks and count_ok and has_price
        report.add(
            "Zip STL count, zeroed headers & price",
            f"claimed_counts={claimed_counts}, price_present={has_price}",
            f"{zp.name}: {stl_count} STLs, header_leaks={header_leaks}, zip_fw_leaks={zip_fw_leaks}",
            "PASS" if ok else "FAIL",
        )
    # 4. Promoted filename hygiene gate
    fn_issues = check_promoted_filename_hygiene(pkg_dir)
    report.add(
        "Promoted filename hygiene",
        "Zero leaked R&D lab codes (V2_XX, E0X, KXX, PathA, Cycle/Wave), no wrong MW_XXX code, no dead umbrella folder",
        "Clean" if not fn_issues else "; ".join(fn_issues),
        "PASS" if not fn_issues else "FAIL",
        "; ".join(fn_issues),
    )
    return report


def _resolve_target(target: str) -> Path:
    p = Path(target)
    if p.exists():
        return p.resolve()
    droot = find_drive_root()
    mw = droot / "04_MakerWorld_Models"
    for cand in sorted(mw.iterdir()):
        if cand.is_dir() and (cand.name.lower() == target.lower() or cand.name.lower().startswith(target.lower() + "_")):
            return cand
    raise FileNotFoundError(f"Could not resolve package target: {target!r}")


def main(argv: Optional[list[str]] = None) -> int:
    ap = argparse.ArgumentParser(prog="cd3d audit", description="Pre-Handoff Reality Audit Gate")
    ap.add_argument("target", help="Model folder path or code (e.g. MW_46AL)")
    ap.add_argument("--platform", choices=["auto", "makerworld", "instagram", "cults3d", "all"], default="auto")
    ap.add_argument("--thumb-out", default=None, help="Output path for rendered 120px thumbnail audit image")
    ap.add_argument("--json", action="store_true", help="Print JSON output instead of Markdown")
    args = ap.parse_args(argv)

    pkg = _resolve_target(args.target)
    thumb_out = Path(args.thumb_out) if args.thumb_out else None

    reports: list[AuditReport] = []
    plat = args.platform
    if plat == "auto":
        if (pkg / "MakerWorld_Ready").is_dir():
            reports.append(audit_makerworld_package(pkg, thumb_out=thumb_out))
        if (pkg / "Instagram_Ready").is_dir():
            reports.append(audit_instagram_package(pkg))
        if list(pkg.glob("VC_*.zip")) or "velvetcaliper" in str(pkg).lower() or "cults" in str(pkg).lower():
            reports.append(audit_cults3d_package(pkg))
    elif plat == "makerworld":
        reports.append(audit_makerworld_package(pkg, thumb_out=thumb_out))
    elif plat == "instagram":
        reports.append(audit_instagram_package(pkg))
    elif plat == "cults3d":
        reports.append(audit_cults3d_package(pkg))
    elif plat == "all":
        if (pkg / "MakerWorld_Ready").is_dir():
            reports.append(audit_makerworld_package(pkg, thumb_out=thumb_out))
        if (pkg / "Instagram_Ready").is_dir():
            reports.append(audit_instagram_package(pkg))
        if list(pkg.glob("*.zip")):
            reports.append(audit_cults3d_package(pkg))

    if args.json:
        print(json.dumps([asdict(r) | {"verdict": r.verdict} for r in reports], indent=2))
    else:
        for r in reports:
            print(r.to_markdown())
            print()

    any_blocked = any(r.verdict != "READY" for r in reports) or not reports
    return 1 if any_blocked else 0


if __name__ == "__main__":
    raise SystemExit(main())
