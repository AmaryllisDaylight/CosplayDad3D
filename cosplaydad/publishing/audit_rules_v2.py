#!/usr/bin/env python3
"""
Cooper-Proof Pre-Handoff Reality Audit v2 Plugin Suite (`audit_rules_v2`)
=========================================================================
Drop-in plugin checks designed to merge directly into
`cosplaydad/publishing/reality_audit.py` without modifying any Drive files
(100% strictly READ-ONLY).

Catches every subtle MakerWorld / GrimDad / VelvetCaliper failure mode
historically caught manually by Cooper (Muse):
  1. Object-Level & Plate-Level `.3mf` Override Truth Extractor
     (global + object + part + plate overrides, preset-name lies, rejected
      non-standard presets like `0.16mm Optimal @BBL P2S`, unused extra
      filament slots, multi-profile coverage, fast C-speed mesh bbox parsing).
  2. True 3D Build-Volume + Brim Arithmetic Gate (A1 Mini / P2S / H2D / H2S)
     (verifies X+2*brim, Y+2*brim, AND Z for both scaling % claims and full
      100% printer-fit claims across all plates and STLs).
  3. Live Cross-Promo Link Validator
     (parses URLs, MW_XXX codes, and "matching X" copy against live
      `catalog_master.json`, `live_makerworld_links.json`,
      `MakerWorld_Publish_Log.md`, and `SHARED_STATE.md` to catch unpublished,
      verifying, withdrawn, shelved, direct-web-only, or stale-slug links).
  4. Word Copy-Paste Rich-Text & BOM Integrity Inspector
     (verifies real Word bold headings, real Word lists vs broken plain-text
      bullets, paragraph spacing, real Word BOM table synced with
      `MODEL_LISTING.md`, exact 10 tags + `grimdad` on MW_5XX, <=50 char title,
      Exclusive OFF, verified live category).
  5. Cover & Gallery Optical Sanity Auditor (pure local CV, zero API calls)
     (2400x1800 Web + 1800x2400 App, hero framing height & safe margins,
      GrimDad 8.8% blue-only bottom-left lockup + zero orange pixels on MW_5XX,
      120px thumbnail contrast/sharpness, >=4 upright real photos across >=3
      genuinely distinct viewpoints via ORB-RANSAC + dHash/pHash clustering).
  6. VelvetCaliper / CosplayDad Bi-Directional Firewall & Terrain SOP Gate
     (zero cross-brand leaks, zero em/en dashes in Nora copy, 1600x1600 + zero
      EXIF on Cults3D, zero `Individual_Single_Piece_3MFs` in MW_5XX, 2-profile
      A1 Mini SOP + IP-clean tabletop checks).
"""

from __future__ import annotations

import json
import math
import re
import struct
import time
import xml.etree.ElementTree as ET
import zipfile
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Set, Tuple

import cv2
import docx
import numpy as np
from PIL import Image, ImageOps

from cosplaydad.config import find_drive_root
from cosplaydad.catalog.publish_log import (
    extract_makerworld_model_id,
    normalize_url,
    parse_makerworld_publish_log,
)
from cosplaydad.publishing.ip_and_seo import BANNED_IP_TOKENS
from cosplaydad.publishing.reality_audit import (
    BRAND_WASTE_TAGS,
    NORA_FIREWALL_STRINGS,
    PRINTER_BUILD_VOLUMES,
    TITLE_FRANCHISE_TOKENS,
    VERIFIED_MW_CATEGORIES,
    AuditReport,
    AuditRow,
)

# ---------------------------------------------------------------------------
# Constants & Canonical Studio Rules
# ---------------------------------------------------------------------------

GRIMDAD_COLLECTION_URL = "https://makerworld.com/en/collections/45271324-grimdad-tabletop"

# Standard Bambu Studio system process preset prefixes accepted by MakerWorld cloud slicer.
# Notably excludes `0.16mm Optimal @BBL P2S` (MakerWorld rejects Optimal on P2S!)
# and `0.12mm High Quality @BBL P2S` (non-standard name!).
VALID_BAMBU_PRESET_PATTERNS: Tuple[re.Pattern[str], ...] = (
    re.compile(r"^0\.08mm\s+(?:Extra\s+Fine|High\s+Quality)\s+@BBL\s+(?:P2S|P1S|P1P|X1C|A1|A1M|H2D|H2S)$", re.I),
    re.compile(r"^0\.12mm\s+(?:Fine|High\s+Quality)\s+@BBL\s+(?:P1S|P1P|X1C|A1|A1M|H2D|H2S)$", re.I),
    re.compile(r"^0\.12mm\s+Fine\s+@BBL\s+P2S$", re.I),
    re.compile(r"^0\.16mm\s+High\s+Quality\s+@BBL\s+(?:P2S|P1S|P1P|X1C|A1|A1M|H2D|H2S)$", re.I),
    re.compile(r"^0\.16mm\s+Optimal\s+@BBL\s+(?:P1S|P1P|X1C|A1|A1M)$", re.I),
    re.compile(r"^0\.20mm\s+(?:Standard|Strength)\s+@BBL\s+(?:P2S|P1S|P1P|X1C|A1|A1M|H2D|H2S)$", re.I),
    re.compile(r"^0\.24mm\s+Draft\s+@BBL\s+(?:P2S|P1S|P1P|X1C|A1|A1M|H2D|H2S)$", re.I),
    re.compile(r"^0\.28mm\s+Extra\s+Draft\s+@BBL\s+(?:P2S|P1S|P1P|X1C|A1|A1M|H2D|H2S)$", re.I),
)

# Known MakerWorld-rejected custom/mismatched presets
REJECTED_BAMBU_PRESETS: Set[str] = {
    "0.16mm optimal @bbl p2s",
    "0.12mm high quality @bbl p2s",
    "0.20mm high quality @bbl p2s",
    "0.20mm high quality @bbl h2s",
    "0.24mm standard @bbl p2s",
}

# CosplayDad3D -> VelvetCaliper leak tokens (must NEVER appear in CosplayDad packages!)
COSPLAYDAD_FORBIDDEN_NORA_LEAKS: Tuple[str, ...] = (
    "velvetcaliper",
    "velvet caliper",
    "nora",
    "accessories.html",
    "cults3d",
    "cults 3d",
    "vc_01",
    "vc_02",
    "vc_03",
    "vc_04",
    "vc_11",
    "vc_100",
    "vc_101",
    "vc_109",
)

# Expanded VelvetCaliper -> CosplayDad firewall tokens
NORA_FIREWALL_EXTENDED: Tuple[str, ...] = tuple(
    sorted(set(NORA_FIREWALL_STRINGS) | {"grimdad", "grim dad", "cosplay dad", "emberstage"})
)

# Terrain / GrimDad extra IP red-list tokens (from MUSE_TERRAIN_PACK_UPLOAD_SOP.md)
TERRAIN_IP_REDLIST: Tuple[str, ...] = tuple(
    sorted(
        set(BANNED_IP_TOKENS)
        | {
            "games workshop",
            "gw",
            "aos",
            "d&d",
            "opr",
            "one page rules",
            "trench crusade",
            "mork borg",
            "mörk borg",
            "imperium",
            "astartes",
            "adeptus",
            "tyranid",
            "necron",
            "ork",
            "eldar",
            "aeldari",
            "chaos space marine",
            "promethium",
            "wtc",
        }
    )
)

from cosplaydad.publishing.filename_hygiene import (
    LEAKED_LAB_FILENAME_RE,
    check_promoted_filename_hygiene,
    sanitize_promoted_filename,
    strip_internal_lab_prefix,
)


# Internal QA/brief filenames allowed in MakerWorld_Ready/ that Cooper skips at upload
INTERNAL_SKIP_FILES: Set[str] = {
    "_audit_120px_thumbs.png",
    "_audit_real_and_fb_photos.jpg",
    "00_makerworld_upload_answers.docx",
    "00_muse_cooper_publish_brief.md",
}

_MW5XX_RE = re.compile(r"(?:^|_)MW_5\d\d[A-Z]?(?:_|$)", re.I)
_MW_SERIES_RANGE_RE = re.compile(r"\bMW_\d{1,3}\s*[–\-]\s*\d{1,3}\b", re.I)
_MW_CODE_RE = re.compile(r"\bMW_(\d{1,3}[A-Z]{0,2}(?:_[A-Z]{2,4})?)\b", re.I)
_VERTEX_BYTES_RE = re.compile(
    rb'<vertex\s+x="([^"]+)"\s+y="([^"]+)"\s+z="([^"]+)"',
)
_NUM_KEEP_BYTES = set(b"0123456789.-+eE")
_NUM_TRANS_TABLE = bytes(b if b in _NUM_KEEP_BYTES else 32 for b in range(256))

# ---------------------------------------------------------------------------
# Data Models (Directly Compatible with `reality_audit.AuditReport`)
# ---------------------------------------------------------------------------


@dataclass
class AuditFinding:
    rule_id: str
    domain: str
    check: str
    copy_claims: str
    actual_value: str
    status: str  # "PASS" | "FAIL" | "WARN" | "UNVERIFIED"
    note: str = ""
    remediation: str = ""


@dataclass
class AuditReportV2:
    package_path: str
    package_name: str
    platform: str
    findings: List[AuditFinding] = field(default_factory=list)
    metrics: Dict[str, Any] = field(default_factory=dict)
    elapsed_sec: float = 0.0

    @property
    def fails(self) -> List[AuditFinding]:
        return [f for f in self.findings if f.status == "FAIL"]

    @property
    def warnings(self) -> List[AuditFinding]:
        return [f for f in self.findings if f.status == "WARN"]

    @property
    def unverified(self) -> List[AuditFinding]:
        return [f for f in self.findings if f.status == "UNVERIFIED"]

    @property
    def verdict(self) -> str:
        if self.fails or self.unverified:
            return "BLOCKED"
        return "READY"

    def add(
        self,
        rule_id: str,
        domain: str,
        check: str,
        copy_claims: str,
        actual_value: str,
        status: str,
        note: str = "",
        remediation: str = "",
    ) -> None:
        self.findings.append(
            AuditFinding(
                rule_id=rule_id,
                domain=domain,
                check=check,
                copy_claims=copy_claims,
                actual_value=actual_value,
                status=status,
                note=note,
                remediation=remediation,
            )
        )

    def to_legacy_report(self) -> AuditReport:
        """Convert to `cosplaydad.publishing.reality_audit.AuditReport` for drop-in merge."""
        rep = AuditReport(package_path=self.package_path, platform=self.platform)
        for f in self.findings:
            st = "PASS" if f.status == "WARN" else f.status
            note = f"[WARN] {f.note}" if f.status == "WARN" else f.note
            rep.add(f.check, f.copy_claims, f.actual_value, st, note)
        return rep

    def to_dict(self) -> Dict[str, Any]:
        return {
            "package_path": self.package_path,
            "package_name": self.package_name,
            "platform": self.platform,
            "verdict": self.verdict,
            "fail_count": len(self.fails),
            "warn_count": len(self.warnings),
            "unverified_count": len(self.unverified),
            "elapsed_sec": round(self.elapsed_sec, 3),
            "findings": [asdict(f) for f in self.findings],
            "metrics": self.metrics,
        }

    def to_markdown(self) -> str:
        lines = [
            f"### Reality Audit v2: `{self.package_name}` ({self.platform}) — **{self.verdict}** "
            f"(`{len(self.fails)}` FAIL, `{len(self.warnings)}` WARN, `{self.elapsed_sec:.2f}s`)",
            "",
            "| Rule ID | Check | Copy Claims | Actual File Value | Status |",
            "| :--- | :--- | :--- | :--- | :---: |",
        ]
        for f in self.findings:
            cc = f.copy_claims.replace("|", "\\|").replace("\n", " ")[:120]
            av = f.actual_value.replace("|", "\\|").replace("\n", " ")[:120]
            lines.append(f"| `{f.rule_id}` | {f.check} | {cc} | {av} | **{f.status}** |")
        if self.fails:
            lines.append("\n**FAILS (Blockers):**")
            for f in self.fails:
                rem = f" -> *Fix:* {f.remediation}" if f.remediation else ""
                lines.append(f"- `{f.rule_id}` ({f.check}): {f.note}{rem}")
        if self.warnings:
            lines.append("\n**WARNINGS (Actionable Hygiene):**")
            for f in self.warnings:
                rem = f" -> *Fix:* {f.remediation}" if f.remediation else ""
                lines.append(f"- `{f.rule_id}` ({f.check}): {f.note}{rem}")
        return "\n".join(lines)


# ---------------------------------------------------------------------------
# Fast Read-Only File & Mesh Helpers
# ---------------------------------------------------------------------------


def read_docx_full(path: Path) -> Dict[str, Any]:
    """Read paragraphs (with style/run/XML metadata), tables, and flattened text from a .docx."""
    doc = docx.Document(str(path))
    paras_meta: List[Dict[str, Any]] = []
    flat_lines: List[str] = []
    w_ns = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"

    for p in doc.paragraphs:
        txt = p.text
        stripped = txt.strip()
        style_name = (p.style.name or "") if p.style else ""
        has_numpr = p._p.find(f".//{w_ns}numPr") is not None
        non_empty_runs = [r for r in p.runs if r.text and r.text.strip()]
        all_bold = bool(non_empty_runs) and all(bool(r.bold) for r in non_empty_runs)
        space_after_pt = 0.0
        if p.paragraph_format and p.paragraph_format.space_after is not None:
            try:
                space_after_pt = float(p.paragraph_format.space_after.pt)
            except Exception:
                space_after_pt = 0.0
        paras_meta.append(
            {
                "text": txt,
                "stripped": stripped,
                "style": style_name,
                "has_numpr": has_numpr,
                "all_bold": all_bold,
                "space_after_pt": space_after_pt,
            }
        )
        if stripped:
            flat_lines.append(stripped)

    tables_data: List[List[List[str]]] = []
    for tbl in doc.tables:
        rows_out: List[List[str]] = []
        for row in tbl.rows:
            cells = [c.text.strip().replace("\n", " ") for c in row.cells]
            rows_out.append(cells)
            flat_lines.append(" | ".join(cells))
        tables_data.append(rows_out)

    return {
        "paragraphs": paras_meta,
        "tables": tables_data,
        "text": "\n".join(flat_lines),
    }


def fast_measure_stl(path: Path) -> Dict[str, Any]:
    """
    Ultra-fast NumPy binary STL measurement (~30x faster than `trimesh.load`),
    with safe ASCII STL fallback. Strictly read-only.
    """
    raw = path.read_bytes()
    header = raw[:80]
    header_zeroed = all(b == 0 for b in header)
    header_ascii = header.rstrip(b"\x00").decode("ascii", "ignore").strip()

    is_binary = False
    tri_count = 0
    if len(raw) >= 84:
        tri_count = struct.unpack_from("<I", raw, 80)[0]
        expected_len = 84 + tri_count * 50
        if expected_len == len(raw) and tri_count > 0:
            is_binary = True

    if is_binary:
        dt = np.dtype(
            [
                ("normal", "<f4", (3,)),
                ("v0", "<f4", (3,)),
                ("v1", "<f4", (3,)),
                ("v2", "<f4", (3,)),
                ("attr", "<u2"),
            ]
        )
        arr = np.frombuffer(raw, dtype=dt, offset=84, count=tri_count)
        verts = np.stack([arr["v0"], arr["v1"], arr["v2"]], axis=1).reshape(-1, 3)
        vmin = verts.min(axis=0)
        vmax = verts.max(axis=0)
        ext = [round(float(x), 2) for x in (vmax - vmin)]
    else:
        # ASCII STL fallback
        xs: List[float] = []
        ys: List[float] = []
        zs: List[float] = []
        for m in re.finditer(rb"vertex\s+([-+0-9.eE]+)\s+([-+0-9.eE]+)\s+([-+0-9.eE]+)", raw):
            xs.append(float(m.group(1)))
            ys.append(float(m.group(2)))
            zs.append(float(m.group(3)))
        tri_count = len(xs) // 3
        if xs:
            ext = [
                round(max(xs) - min(xs), 2),
                round(max(ys) - min(ys), 2),
                round(max(zs) - min(zs), 2),
            ]
        else:
            ext = [0.0, 0.0, 0.0]

    units_guess = "meters_WARNING" if (max(ext) > 0 and max(ext) < 5.0) else "mm"
    return {
        "file": path.name,
        "bbox_mm": tuple(ext),
        "tris": int(tri_count),
        "units_guess": units_guess,
        "header_zeroed": header_zeroed,
        "header_text": header_ascii[:60],
    }


def _parse_3mf_transform(tf_str: Optional[str]) -> np.ndarray:
    """Parse 3MF 12-float column/row affine transform string into 4x4 homogeneous matrix."""
    mat = np.eye(4, dtype=np.float64)
    if not tf_str:
        return mat
    vals = [float(x) for x in tf_str.split()]
    if len(vals) != 12:
        return mat
    # 3MF spec: m00 m01 m02 m10 m11 m12 m20 m21 m22 m30 m31 m32 (row-vector premultiply: [x y z 1] * M)
    mat[0, :3] = vals[0:3]
    mat[1, :3] = vals[3:6]
    mat[2, :3] = vals[6:9]
    mat[3, :3] = vals[9:12]
    return mat


def _apply_3mf_transform_bbox(bbox_min: np.ndarray, bbox_max: np.ndarray, mat: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
    """Transform all 8 corners of a local AABB through 3MF transform matrix -> world AABB."""
    corners = np.array(
        [
            [x, y, z, 1.0]
            for x in (bbox_min[0], bbox_max[0])
            for y in (bbox_min[1], bbox_max[1])
            for z in (bbox_min[2], bbox_max[2])
        ],
        dtype=np.float64,
    )
    world = (corners @ mat)[:, :3]
    return world.min(axis=0), world.max(axis=0)


def _extract_vertices_minmax(vslice: bytes) -> Optional[Tuple[np.ndarray, np.ndarray, int]]:
    """C-speed NumPy min/max extraction from XML `<vertices>...</vertices>` bytes."""
    if b"p:" not in vslice and b"xmlns" not in vslice and b"encoding" not in vslice:
        cleaned = vslice.replace(b"vertex", b"      ").translate(_NUM_TRANS_TABLE)
        arr = np.fromstring(cleaned, sep=" ", dtype=np.float64)
        if arr.size >= 3 and arr.size % 3 == 0:
            pts = arr.reshape(-1, 3)
            return pts.min(axis=0), pts.max(axis=0), int(len(pts))
    verts_raw = _VERTEX_BYTES_RE.findall(vslice)
    if not verts_raw:
        return None
    pts = np.array(verts_raw, dtype=np.float64)
    return pts.min(axis=0), pts.max(axis=0), int(len(pts))


def _fast_model_mesh_bboxes(
    xml_bytes: bytes,
    *,
    single_object_hint: bool = False,
) -> Dict[str, Dict[str, Any]]:
    """
    Ultra-fast non-backtracking extraction of per-object AABBs from a `.model` file.
    Skips `<triangles>` entirely and uses C-level `bytes.translate` + `np.fromstring`
    (~25-40x faster than ElementTree DOM parsing on 300k-tri meshes).
    """
    out: Dict[str, Dict[str, Any]] = {}
    pos = 0
    while True:
        obj_start = xml_bytes.find(b"<object", pos)
        if obj_start < 0:
            break
        tag_end = xml_bytes.find(b">", obj_start)
        if tag_end < 0:
            break
        attrs = xml_bytes[obj_start + 7 : tag_end]
        id_m = re.search(rb'\bid="([^"]+)"', attrs)
        oid = id_m.group(1).decode("utf-8", "replace") if id_m else ""

        # Check if this object contains <vertices> or <components>
        next_obj = xml_bytes.find(b"<object", tag_end + 1)
        obj_end = xml_bytes.find(b"</object>", tag_end + 1)
        limit = obj_end if obj_end >= 0 else (next_obj if next_obj >= 0 else len(xml_bytes))

        v_start = xml_bytes.find(b"<vertices>", tag_end + 1, limit)
        if v_start >= 0:
            v_end = xml_bytes.find(b"</vertices>", v_start + 10, limit)
            if v_end > v_start:
                mm = _extract_vertices_minmax(xml_bytes[v_start + 10 : v_end])
                if mm is not None:
                    vmin, vmax, n_verts = mm
                    out[oid] = {
                        "type": "mesh",
                        "verts": n_verts,
                        "min": vmin,
                        "max": vmax,
                        "bbox_mm": tuple(round(float(x), 2) for x in (vmax - vmin)),
                    }
            if single_object_hint:
                break
        else:
            body = xml_bytes[tag_end + 1 : limit]
            if b"<component" in body:
                comps = []
                for cm in re.finditer(rb"<component\b([^>]*)/?>", body):
                    cat = cm.group(1)
                    p_m = re.search(rb'path="([^"]+)"', cat)
                    o_m = re.search(rb'objectid="([^"]+)"', cat)
                    t_m = re.search(rb'transform="([^"]+)"', cat)
                    comps.append(
                        {
                            "path": p_m.group(1).decode("utf-8", "replace").lstrip("/") if p_m else "",
                            "objectid": o_m.group(1).decode("utf-8", "replace") if o_m else "",
                            "transform": t_m.group(1).decode("utf-8", "replace") if t_m else None,
                        }
                    )
                if comps:
                    out[oid] = {"type": "components", "components": comps}

        if obj_end < 0:
            break
        pos = obj_end + 9
    return out


def _read_model_early_stop(z: zipfile.ZipFile, name: str, single_object_hint: bool) -> bytes:
    """
    Stream-read a `.model` archive member; when `single_object_hint` is True,
    stop DEFLATE decompression immediately after `</vertices>` (skipping ~75% `<triangles>`!).
    """
    if not single_object_hint:
        return z.read(name)
    chunks: List[bytes] = []
    with z.open(name) as fp:
        while True:
            ch = fp.read(262144)
            if not ch:
                break
            chunks.append(ch)
            if b"</vertices>" in ch:
                break
    return b"".join(chunks)


# ---------------------------------------------------------------------------
# Rule 1: Object-Level & Plate-Level .3mf Override Truth Extractor
# ---------------------------------------------------------------------------


def extract_3mf_truth_v2(
    path: Path,
    *,
    crc_bbox_cache: Optional[Dict[Tuple[int, int], Dict[str, Dict[str, Any]]]] = None,
) -> Dict[str, Any]:
    """
    Extract complete ground-truth settings from a `.3mf` archive:
      - Global `project_settings.config`
      - Per-object AND per-part overrides from `model_settings.config`
      - Per-plate overrides & object placement from `model_settings.config`
      - Sliced filament truth from `slice_info.config` (if present)
      - Unused extra filament slots detection
      - True oriented per-object and per-plate 3D bounding boxes (fast regex+NumPy)
    """
    info: Dict[str, Any] = {
        "file": path.name,
        "path": str(path),
        "project_settings": {},
        "objects": [],
        "plates": [],
        "slice_info": {"present": False, "filaments": [], "total_grams": 0.0, "plates_sliced": 0},
        "plate_bboxes_mm": {},
        "max_plate_bbox_mm": (0.0, 0.0, 0.0),
    }

    with zipfile.ZipFile(path, "r") as z:
        names = set(z.namelist())
        if "Metadata/project_settings.config" in names:
            info["project_settings"] = json.loads(
                z.read("Metadata/project_settings.config").decode("utf-8", "replace")
            )

        ps = info["project_settings"]

        # Parse slice_info.config if present (exact sliced filament truth!)
        if "Metadata/slice_info.config" in names:
            try:
                si_root = ET.fromstring(z.read("Metadata/slice_info.config"))
                si_fils = []
                total_g = 0.0
                for fel in si_root.findall(".//filament"):
                    ug = float(fel.attrib.get("used_g", "0") or "0")
                    si_fils.append(
                        {
                            "id": fel.attrib.get("id", ""),
                            "type": fel.attrib.get("type", ""),
                            "color": fel.attrib.get("color", ""),
                            "used_g": round(ug, 2),
                        }
                    )
                    total_g += ug
                plates_sliced = len(si_root.findall(".//plate"))
                info["slice_info"] = {
                    "present": True,
                    "filaments": si_fils,
                    "used_filament_ids": sorted({f["id"] for f in si_fils if f["used_g"] > 0}),
                    "total_grams": round(total_g, 2),
                    "plates_sliced": plates_sliced,
                }
            except Exception:
                pass

        # Parse model_settings.config: per-object, per-part, AND per-plate overrides!
        obj_map: Dict[str, Dict[str, Any]] = {}
        plate_list: List[Dict[str, Any]] = []
        if "Metadata/model_settings.config" in names:
            root = ET.fromstring(z.read("Metadata/model_settings.config"))
            for obj_el in root.findall("object"):
                oid = obj_el.attrib.get("id", "")
                meta = {
                    m.attrib["key"]: m.attrib["value"]
                    for m in obj_el.findall("metadata")
                    if "key" in m.attrib and "value" in m.attrib
                }
                face_count = None
                for m in obj_el.findall("metadata"):
                    if "face_count" in m.attrib:
                        try:
                            face_count = int(m.attrib["face_count"])
                        except ValueError:
                            pass

                # Also collect per-part overrides inside this object!
                part_overrides: List[Dict[str, Any]] = []
                part_extruders: Set[int] = set()
                source_files: List[str] = []
                for part_el in obj_el.findall("part"):
                    pmeta = {
                        pm.attrib["key"]: pm.attrib["value"]
                        for pm in part_el.findall("metadata")
                        if "key" in pm.attrib and "value" in pm.attrib
                    }
                    if "source_file" in pmeta:
                        source_files.append(pmeta["source_file"])
                    if "extruder" in pmeta and str(pmeta["extruder"]).isdigit():
                        ex_i = int(pmeta["extruder"])
                        if ex_i >= 1:
                            part_extruders.add(ex_i)
                    if pmeta:
                        part_overrides.append(pmeta)

                obj_ex = int(meta["extruder"]) if str(meta.get("extruder", "")).isdigit() else 1
                used_ex_for_obj = sorted(part_extruders) if part_extruders else [obj_ex]

                def _obj_or_part(key: str) -> Optional[str]:
                    if key in meta:
                        return meta[key]
                    pvals = [pm[key] for pm in part_overrides if key in pm]
                    if pvals:
                        return pvals[0]
                    return None

                obj_map[oid] = {
                    "id": oid,
                    "name": meta.get("name", f"object_{oid}"),
                    "extruder": obj_ex,
                    "used_extruders": used_ex_for_obj,
                    "face_count": face_count,
                    "layer_height": _obj_or_part("layer_height"),
                    "wall_loops": _obj_or_part("wall_loops"),
                    "sparse_infill_density": _obj_or_part("sparse_infill_density"),
                    "sparse_infill_pattern": _obj_or_part("sparse_infill_pattern"),
                    "brim_type": _obj_or_part("brim_type"),
                    "brim_width": _obj_or_part("brim_width"),
                    "enable_support": _obj_or_part("enable_support"),
                    "support_type": _obj_or_part("support_type"),
                    "support_style": _obj_or_part("support_style"),
                    "support_on_build_plate_only": _obj_or_part("support_on_build_plate_only"),
                    "source_files": source_files,
                    "part_overrides": part_overrides,
                    "raw_meta": meta,
                }

            for pl_el in root.findall("plate"):
                pmeta = {
                    m.attrib["key"]: m.attrib["value"]
                    for m in pl_el.findall("metadata")
                    if "key" in m.attrib and "value" in m.attrib
                }
                insts = [
                    {
                        m.attrib["key"]: m.attrib["value"]
                        for m in mi.findall("metadata")
                        if "key" in m.attrib and "value" in m.attrib
                    }
                    for mi in pl_el.findall("model_instance")
                ]
                plate_overrides = {
                    k: v
                    for k, v in pmeta.items()
                    if k
                    in (
                        "layer_height",
                        "plate_layer_height",
                        "wall_loops",
                        "sparse_infill_density",
                        "sparse_infill_pattern",
                        "brim_type",
                        "brim_width",
                        "enable_support",
                        "support_type",
                        "support_style",
                        "support_on_build_plate_only",
                        "curr_bed_type",
                    )
                }
                plate_list.append(
                    {
                        "id": pmeta.get("plater_id", str(len(plate_list) + 1)),
                        "name": pmeta.get("plater_name", ""),
                        "overrides": plate_overrides,
                        "instances": insts,
                    }
                )

        # Map each object_id -> plate overrides (if any plate carries overrides)
        obj_plate_overrides: Dict[str, Dict[str, str]] = {}
        obj_to_plate: Dict[str, str] = {}
        for pl in plate_list:
            for inst in pl["instances"]:
                oid = inst.get("object_id", "")
                if oid:
                    obj_to_plate[oid] = pl["id"]
                    if pl["overrides"]:
                        obj_plate_overrides[oid] = pl["overrides"]

        # Fast C-speed extraction of per-model mesh AABBs + build transforms
        # Step 1: parse 3D/3dmodel.model first to know which sub-model files are single-object
        sub_meshes: Dict[str, Dict[str, Dict[str, Any]]] = {}
        root_model = "3D/3dmodel.model"
        root_bytes = b""
        refs_per_submodel: Dict[str, Set[str]] = {}
        if root_model in names:
            root_bytes = z.read(root_model)
            sub_meshes[root_model] = _fast_model_mesh_bboxes(root_bytes)
            for entry in sub_meshes[root_model].values():
                if entry.get("type") == "components":
                    for c in entry.get("components", []):
                        cp = c.get("path", "")
                        if cp:
                            refs_per_submodel.setdefault(cp, set()).add(c.get("objectid", ""))

        # Step 2: parse referenced sub-model files with DEFLATE early-stop + CRC32 dedup cache!
        for n in sorted(names):
            if not n.endswith(".model") or n == root_model:
                continue
            zi = z.getinfo(n)
            cache_key = (zi.CRC, zi.file_size)
            if crc_bbox_cache is not None and cache_key in crc_bbox_cache:
                sub_meshes[n] = crc_bbox_cache[cache_key]
                continue
            single_hint = n.startswith("3D/Objects/") and len(refs_per_submodel.get(n, set())) <= 1
            raw_m = _read_model_early_stop(z, n, single_object_hint=single_hint)
            parsed_m = _fast_model_mesh_bboxes(raw_m, single_object_hint=single_hint)
            sub_meshes[n] = parsed_m
            if crc_bbox_cache is not None:
                crc_bbox_cache[cache_key] = parsed_m

        # Resolve world-space bounding boxes of top-level objects in 3D/3dmodel.model
        obj_world_bboxes: Dict[str, Tuple[np.ndarray, np.ndarray]] = {}
        if root_model in names:
            root_objs = sub_meshes.get(root_model, {})

            def _resolve_local_bbox(model_name: str, oid: str) -> Optional[Tuple[np.ndarray, np.ndarray]]:
                entry = sub_meshes.get(model_name, {}).get(oid)
                if not entry:
                    return None
                if entry["type"] == "mesh":
                    return entry["min"], entry["max"]
                mins, maxs = [], []
                for c in entry.get("components", []):
                    c_path = c["path"] or model_name
                    c_bb = _resolve_local_bbox(c_path, c["objectid"])
                    if c_bb is not None:
                        cmat = _parse_3mf_transform(c.get("transform"))
                        wmin, wmax = _apply_3mf_transform_bbox(c_bb[0], c_bb[1], cmat)
                        mins.append(wmin)
                        maxs.append(wmax)
                if mins:
                    return np.min(mins, axis=0), np.max(maxs, axis=0)
                return None

            # Parse <build><item objectid="..." transform="..."/></build>
            build_m = re.search(rb"<build\b[^>]*>(.*?)</build>", root_bytes, re.S)
            if build_m:
                for im in re.finditer(rb"<item\b([^>]*)/?>", build_m.group(1)):
                    iat = im.group(1)
                    oid_m = re.search(rb'objectid="([^"]+)"', iat)
                    tf_m = re.search(rb'transform="([^"]+)"', iat)
                    if not oid_m:
                        continue
                    oid = oid_m.group(1).decode("utf-8", "replace")
                    tf_s = tf_m.group(1).decode("utf-8", "replace") if tf_m else None
                    lbb = _resolve_local_bbox(root_model, oid)
                    if lbb is not None:
                        wmin, wmax = _apply_3mf_transform_bbox(lbb[0], lbb[1], _parse_3mf_transform(tf_s))
                        if oid in obj_world_bboxes:
                            pmin, pmax = obj_world_bboxes[oid]
                            obj_world_bboxes[oid] = (np.minimum(pmin, wmin), np.maximum(pmax, wmax))
                        else:
                            obj_world_bboxes[oid] = (wmin, wmax)

            # Fallback if no build items matched
            if not obj_world_bboxes:
                for oid in root_objs:
                    lbb = _resolve_local_bbox(root_model, oid)
                    if lbb is not None:
                        obj_world_bboxes[oid] = lbb

        # Compute per-plate occupied bounding box (X span, Y span, max Z)
        plate_bboxes: Dict[str, Tuple[float, float, float]] = {}
        if plate_list and obj_world_bboxes:
            for pl in plate_list:
                pmins, pmaxs = [], []
                for inst in pl["instances"]:
                    oid = inst.get("object_id", "")
                    if oid in obj_world_bboxes:
                        pmins.append(obj_world_bboxes[oid][0])
                        pmaxs.append(obj_world_bboxes[oid][1])
                if pmins:
                    mn = np.min(pmins, axis=0)
                    mx = np.max(pmaxs, axis=0)
                    # Note: Z height is object height (mx[2] - mn[2]), X/Y span is plate footprint
                    plate_bboxes[pl["id"]] = (
                        round(float(mx[0] - mn[0]), 2),
                        round(float(mx[1] - mn[1]), 2),
                        round(float(mx[2] - mn[2]), 2),
                    )
        elif obj_world_bboxes:
            mn = np.min([v[0] for v in obj_world_bboxes.values()], axis=0)
            mx = np.max([v[1] for v in obj_world_bboxes.values()], axis=0)
            plate_bboxes["1"] = (
                round(float(mx[0] - mn[0]), 2),
                round(float(mx[1] - mn[1]), 2),
                round(float(mx[2] - mn[2]), 2),
            )

        info["objects"] = list(obj_map.values())
        info["plates"] = plate_list
        info["plate_bboxes_mm"] = plate_bboxes
        if plate_bboxes:
            info["max_plate_bbox_mm"] = (
                max(b[0] for b in plate_bboxes.values()),
                max(b[1] for b in plate_bboxes.values()),
                max(b[2] for b in plate_bboxes.values()),
            )

    # Compute effective settings across precedence hierarchy:
    # Object/Part override > Plate override > Global project_settings.config
    ps = info["project_settings"]

    def _effective_values(key: str, default: str = "?", plate_alias: Optional[str] = None) -> List[str]:
        global_val = str(ps.get(key, default))
        if not info["objects"]:
            # Still check plate overrides if any
            pvals = []
            for pl in info["plates"]:
                ov = pl.get("overrides", {})
                v = ov.get(key) or (ov.get(plate_alias) if plate_alias else None)
                pvals.append(str(v) if v is not None else global_val)
            return list(dict.fromkeys(pvals)) if pvals else [global_val]
        vals: List[str] = []
        for o in info["objects"]:
            v = o.get(key)
            if v is None:
                pov = obj_plate_overrides.get(o["id"], {})
                v = pov.get(key) or (pov.get(plate_alias) if plate_alias else None)
            vals.append(str(v) if v is not None else global_val)
        return list(dict.fromkeys(vals))

    eff_lh_list = _effective_values("layer_height", plate_alias="plate_layer_height")
    eff_walls_list = _effective_values("wall_loops")
    eff_infill_list = _effective_values("sparse_infill_density")
    eff_pattern_list = _effective_values("sparse_infill_pattern")
    eff_sup_en_list = _effective_values("enable_support", default="0")
    eff_sup_type_list = _effective_values("support_type")
    eff_sup_style_list = _effective_values("support_style")
    eff_bpo_list = _effective_values("support_on_build_plate_only", default="0")
    eff_brim_type_list = _effective_values("brim_type", default="no_brim")
    eff_brim_width_list = _effective_values("brim_width", default="0")

    # Determine effective active brim width (largest active brim width across objects/plates)
    active_brim_widths: List[float] = []
    active_brim_types: List[str] = []
    global_bt = str(ps.get("brim_type", "no_brim"))
    global_bw = str(ps.get("brim_width", "0"))
    if info["objects"]:
        for o in info["objects"]:
            pov = obj_plate_overrides.get(o["id"], {})
            bt = o.get("brim_type") or pov.get("brim_type") or global_bt
            bw = o.get("brim_width") or pov.get("brim_width") or global_bw
            if bt and bt != "no_brim":
                active_brim_types.append(str(bt))
                try:
                    active_brim_widths.append(float(bw))
                except (TypeError, ValueError):
                    pass
    else:
        if global_bt != "no_brim":
            active_brim_types.append(global_bt)
            try:
                active_brim_widths.append(float(global_bw))
            except (TypeError, ValueError):
                pass

    max_active_brim_mm = max(active_brim_widths, default=0.0)
    # Note: auto_brim defaults to 0 added footprint unless brim is actually enabled on outer perimeter
    effective_brim_for_fit_mm = (
        max_active_brim_mm
        if any(bt in ("outer_only", "outer_and_inner", "brim_outer_only") for bt in active_brim_types)
        else 0.0
    )

    # Filament slot analysis (detect unused extra filament slots!)
    fil_types = ps.get("filament_type", []) or []
    fil_ids = ps.get("filament_settings_id", []) or []
    fil_cols = ps.get("filament_colour", []) or []
    defined_slot_count = max(len(fil_types), len(fil_ids), len(fil_cols))
    used_extruders: Set[int] = set()
    for o in info["objects"]:
        for ex in o.get("used_extruders", [o.get("extruder", 1)]):
            used_extruders.add(int(ex))
    if not used_extruders:
        used_extruders = {1}

    used_fils: List[str] = []
    for ex in sorted(used_extruders):
        idx = max(0, ex - 1)
        ft = fil_types[idx] if idx < len(fil_types) else "?"
        fid = fil_ids[idx] if idx < len(fil_ids) else "?"
        used_fils.append(f"E{ex}:{ft} ({fid})")

    unused_slot_indices = [i + 1 for i in range(defined_slot_count) if (i + 1) not in used_extruders]
    distinct_defined_fids = len(set(fil_ids)) if fil_ids else 0
    distinct_defined_cols = len({c.lower() for c in fil_cols if c}) if fil_cols else 0

    preset_id = str(ps.get("print_settings_id", "?"))
    preset_lh_match = re.search(r"(0\.\d+)\s*mm", preset_id, re.I)
    preset_named_lh = float(preset_lh_match.group(1)) if preset_lh_match else None
    eff_lh_floats: List[float] = []
    for v in eff_lh_list:
        try:
            eff_lh_floats.append(float(v))
        except ValueError:
            pass
    preset_lh_mismatch = bool(
        preset_named_lh is not None
        and eff_lh_floats
        and any(abs(x - preset_named_lh) > 1e-4 for x in eff_lh_floats)
    )

    info["summary"] = {
        "layer_height": ", ".join(eff_lh_list),
        "layer_height_values": eff_lh_floats,
        "global_layer_height": str(ps.get("layer_height", "?")),
        "initial_layer_print_height": str(ps.get("initial_layer_print_height", "?")),
        "print_settings_id": preset_id,
        "preset_named_lh": preset_named_lh,
        "preset_lh_mismatch": preset_lh_mismatch,
        "wall_loops": ", ".join(eff_walls_list),
        "wall_loops_set": {x.strip() for x in eff_walls_list if x.strip() and x.strip() != "?"},
        "sparse_infill_density": ", ".join(eff_infill_list),
        "sparse_infill_density_set": {x.strip() for x in eff_infill_list if x.strip() and x.strip() != "?"},
        "sparse_infill_pattern": ", ".join(eff_pattern_list),
        "enable_support": ", ".join(eff_sup_en_list),
        "support_enabled": "1" in {x.strip() for x in eff_sup_en_list},
        "support_type": ", ".join(eff_sup_type_list),
        "support_style": ", ".join(eff_sup_style_list),
        "support_on_build_plate_only": ", ".join(eff_bpo_list),
        "support_bpo_enabled": "1" in {x.strip() for x in eff_bpo_list},
        "support_top_z_distance": str(ps.get("support_top_z_distance", "?")),
        "global_brim_type": global_bt,
        "global_brim_width": global_bw,
        "effective_brim_types": list(dict.fromkeys(active_brim_types)) or [global_bt],
        "effective_brim_widths_mm": sorted(set(active_brim_widths)),
        "max_active_brim_mm": max_active_brim_mm,
        "effective_brim_for_fit_mm": effective_brim_for_fit_mm,
        "filament": ", ".join(used_fils),
        "defined_filament_slots": defined_slot_count,
        "used_extruders": sorted(used_extruders),
        "unused_filament_slots": unused_slot_indices,
        "distinct_defined_filament_ids": distinct_defined_fids,
        "distinct_defined_colors": distinct_defined_cols,
        "slice_info_used_filaments": info["slice_info"].get("used_filament_ids", []),
        "printer_model": str(ps.get("printer_model", "?")),
        "printer_settings_id": str(ps.get("printer_settings_id", "?")),
        "plate_count": len(info["plates"]) or 1,
        "object_count": len(info["objects"]),
        "max_plate_bbox_mm": info["max_plate_bbox_mm"],
    }
    return info


def is_standard_bambu_preset(preset_id: str) -> Tuple[bool, str]:
    """Check whether `print_settings_id` is an accepted standard Bambu Studio system preset."""
    p = (preset_id or "").strip()
    if not p or p == "?":
        return False, "Missing print_settings_id in project_settings.config"
    low = p.lower()
    if low in REJECTED_BAMBU_PRESETS:
        return False, f"Preset {p!r} is known to be REJECTED by MakerWorld cloud slicer as custom/unsupported!"
    if any(tok in low for tok in ("copy", "custom", "user", "test", "my ")):
        return False, f"Custom/user preset {p!r} is forbidden (use standard @BBL system presets only)"
    if any(rx.match(p) for rx in VALID_BAMBU_PRESET_PATTERNS):
        return True, "Standard Bambu system preset"
    if "@bbl " not in low:
        return False, f"Preset {p!r} lacks standard '@BBL <Printer>' suffix"
    return False, f"Unrecognized non-standard preset name {p!r}"


def _extract_layer_height_claims(text: str) -> List[float]:
    """
    Extract explicit layer-height claims from copy while excluding initial/first-layer
    heights and support top-Z distance values (handles markdown backticks/bold cleanly).
    """
    claims: Set[float] = set()
    for raw_line in text.splitlines():
        # Strip inline markdown ticks/asterisks so "`0.20 mm` initial layer" & "`0.20 mm` top Z distance" match cleanly!
        line = re.sub(r"[`*]", "", raw_line)
        low = line.lower()
        cleaned = re.sub(
            r"(?:initial|first)[\s\-]+layer[^,\n;)]*0\.\d+\s*mm|"
            r"0\.\d+\s*mm\s*(?:initial|first)[\s\-]*layer|"
            r"(?:top\s*)?z[\s\-]*distance[^,\n;)]*0\.\d+\s*mm|"
            r"0\.\d+\s*mm\s*(?:top\s*)?z[\s\-]*distance|"
            r"nozzle[^,\n;)]*0\.\d+\s*mm|0\.\d+\s*mm\s*nozzle|"
            r"0\.\d+\s*mm\s*diffuser",
            " ",
            line,
            flags=re.I,
        )
        # Skip pure Bambu preset name mentions when explicitly quoting preset ID (`@BBL`)
        cleaned_no_preset = re.sub(r"0\.\d+mm\s+[A-Za-z ]+@BBL\s+[A-Za-z0-9]+", " ", cleaned, flags=re.I)

        # Case 1: explicit "0.XX mm layer" or "0.XX/0.YY mm layer"
        for m in re.finditer(
            r"(?<!\d)(0\.(?:08|10|12|16|20|24|28))(?:\s*/\s*(0\.(?:08|10|12|16|20|24|28)))?\s*mm\s+layer",
            cleaned_no_preset,
            re.I,
        ):
            claims.add(float(m.group(1)))
            if m.group(2):
                claims.add(float(m.group(2)))

        # Case 2: line starts with or contains "Layer Height" label (e.g. table row "Layer Height | 0.16 mm")
        if re.search(r"layer\s*height", low):
            for m in re.finditer(r"(?<!\d)(0\.(?:08|10|12|16|20|24|28))\s*mm", cleaned_no_preset, re.I):
                claims.add(float(m.group(1)))

    return sorted(claims)


def _check_3mf_suite(
    report: AuditReportV2,
    tmfs: List[Path],
    mw_core_copy: str,
    all_copy: str,
) -> List[Dict[str, Any]]:
    """Run Rule Suite 1 across ALL .3mf profiles in MakerWorld_Ready/."""
    if not tmfs:
        report.add(
            "3mf_presence",
            "3mf_truth",
            "3MF profile presence",
            "Expected >=1 .3mf in MakerWorld_Ready/",
            "0 .3mf files found",
            "FAIL",
            "No .3mf print profile staged in MakerWorld_Ready/",
            "Export and stage a verified standard-preset Bambu .3mf profile in MakerWorld_Ready/.",
        )
        return []

    crc_cache: Dict[Tuple[int, int], Dict[str, Dict[str, Any]]] = {}
    parsed: List[Dict[str, Any]] = [extract_3mf_truth_v2(p, crc_bbox_cache=crc_cache) for p in tmfs]
    report.metrics["3mf_profiles"] = [
        {
            "file": t["file"],
            "preset": t["summary"]["print_settings_id"],
            "effective_lh": t["summary"]["layer_height"],
            "walls": t["summary"]["wall_loops"],
            "infill": t["summary"]["sparse_infill_density"],
            "brim": f"{t['summary']['effective_brim_types']} {t['summary']['max_active_brim_mm']}mm",
            "defined_slots": t["summary"]["defined_filament_slots"],
            "used_extruders": t["summary"]["used_extruders"],
            "plates": t["summary"]["plate_count"],
        }
        for t in parsed
    ]

    # 1A. Standard Bambu Preset Check (across ALL profiles!)
    bad_presets: List[str] = []
    for t in parsed:
        ok_p, why_p = is_standard_bambu_preset(t["summary"]["print_settings_id"])
        if not ok_p:
            bad_presets.append(f"{t['file']}: {why_p}")
    report.add(
        "3mf_standard_preset",
        "3mf_truth",
        "Standard Bambu preset",
        "Standard @BBL system presets only",
        ", ".join(f"{t['file']}={t['summary']['print_settings_id']}" for t in parsed),
        "PASS" if not bad_presets else "FAIL",
        "" if not bad_presets else "; ".join(bad_presets),
        "" if not bad_presets else "Re-export .3mf using a standard Bambu preset (e.g. `0.20mm Standard @BBL P2S` or `0.16mm High Quality @BBL P2S`).",
    )

    # 1B. Effective Layer Height vs Preset-Name Lie vs Copy
    all_eff_lh: Set[float] = set()
    preset_lies: List[str] = []
    for t in parsed:
        s = t["summary"]
        for v in s["layer_height_values"]:
            all_eff_lh.add(round(v, 3))
        if s["preset_lh_mismatch"]:
            preset_lies.append(
                f"{t['file']}: preset name says {s['preset_named_lh']:.2f}mm ({s['print_settings_id']}) "
                f"but effective layer_height={s['layer_height']}mm"
            )

    copy_lh_claims = _extract_layer_height_claims(mw_core_copy)
    # Also check if copy still quotes an old rejected preset name like "0.16mm Optimal"
    stale_optimal = bool(re.search(r"0\.16\s*mm\s+Optimal", mw_core_copy, re.I)) and not any(
        "optimal" in t["summary"]["print_settings_id"].lower() for t in parsed
    )

    lh_issues: List[str] = []
    if not copy_lh_claims:
        lh_issues.append("Layer height not stated in Upload DOCX / MODEL_LISTING.md")
    else:
        bad_claims = [c for c in copy_lh_claims if all(abs(c - e) > 1e-4 for e in all_eff_lh)]
        if bad_claims:
            lh_issues.append(
                f"Copy claims layer height {[f'{x:.2f}mm' for x in bad_claims]} "
                f"!= effective 3MF {[f'{x:.2f}mm' for x in sorted(all_eff_lh)]}"
            )
        missing_eff = [e for e in sorted(all_eff_lh) if all(abs(e - c) > 1e-4 for c in copy_lh_claims)]
        if missing_eff:
            lh_issues.append(
                f"Effective 3MF layer height {[f'{x:.2f}mm' for x in missing_eff]} omitted from copy"
            )
    if stale_optimal:
        lh_issues.append("Copy still mentions stale '0.16mm Optimal' preset name not present in .3mf")

    # Preset-name lie is a FAIL if copy repeated the lie OR if preset itself doesn't match effective LH!
    if preset_lies and lh_issues:
        lh_issues = preset_lies + lh_issues

    report.add(
        "3mf_effective_layer_height",
        "3mf_truth",
        "Effective layer height (override truth)",
        ", ".join(f"{x:.2f}mm" for x in copy_lh_claims) or "not stated",
        ", ".join(f"{x:.2f}mm" for x in sorted(all_eff_lh))
        + (f" [PRESET OVERRIDE: {'; '.join(preset_lies)}]" if preset_lies else ""),
        "PASS" if not lh_issues else "FAIL",
        "; ".join(lh_issues),
        "Update Upload DOCX & MODEL_LISTING.md layer height to match the REAL effective object/plate/global .3mf layer_height (never trust preset names)."
        if lh_issues
        else "",
    )

    # 1C. Wall Loops (union across all profiles/objects)
    eff_walls: Set[str] = set()
    for t in parsed:
        eff_walls |= t["summary"]["wall_loops_set"]
    wall_claims = set(re.findall(r"(\d+)\s*(?:wall\s*loops?|walls?)", mw_core_copy, re.I))
    wall_ok = bool(wall_claims) and (eff_walls <= wall_claims) and (wall_claims <= eff_walls)
    report.add(
        "3mf_wall_loops",
        "3mf_truth",
        "Effective wall loops",
        ", ".join(sorted(wall_claims)) or "not stated",
        ", ".join(sorted(eff_walls)),
        "PASS" if wall_ok else "FAIL",
        "" if wall_ok else f"Copy walls {sorted(wall_claims)} != effective 3MF wall_loops {sorted(eff_walls)}",
        "Align wall loop count in Upload DOCX & MODEL_LISTING.md with actual .3mf object/global wall_loops."
        if not wall_ok
        else "",
    )

    # 1D. Infill Density & Pattern
    eff_infill: Set[str] = set()
    eff_patterns: Set[str] = set()
    for t in parsed:
        eff_infill |= t["summary"]["sparse_infill_density_set"]
        for p in t["summary"]["sparse_infill_pattern"].split(","):
            ps_clean = p.strip().lower().replace(" ", "").replace("-", "")
            if ps_clean and ps_clean != "?":
                eff_patterns.add(ps_clean)

    inf_claims = set(
        re.findall(
            r"(\d+%)\s*(?:aligned[\s\-]*rectilinear|gyroid|grid|cubic|rectilinear|adaptive\s+cubic|lightning|honeycomb|infill)",
            mw_core_copy,
            re.I,
        )
    )
    inf_ok = bool(inf_claims) and (eff_infill <= inf_claims) and (inf_claims <= eff_infill)
    report.add(
        "3mf_infill_density",
        "3mf_truth",
        "Effective infill density",
        ", ".join(sorted(inf_claims)) or "not stated",
        ", ".join(sorted(eff_infill)),
        "PASS" if inf_ok else "FAIL",
        "" if inf_ok else f"Copy infill {sorted(inf_claims)} != effective 3MF {sorted(eff_infill)}",
        "Align infill percentage claims in copy with real effective .3mf sparse_infill_density."
        if not inf_ok
        else "",
    )

    pat_matches = re.findall(
        r"(?:\d+%\s*(aligned[\s\-]*rectilinear|gyroid|grid|cubic|rectilinear|adaptive cubic|lightning|honeycomb)\b|"
        r"\b(aligned[\s\-]*rectilinear|gyroid|grid|cubic|rectilinear|adaptive cubic|lightning|honeycomb)\s+infill\b)",
        mw_core_copy,
        re.I,
    )
    pat_claims = {
        (a or b).lower().replace(" ", "").replace("-", "")
        for a, b in pat_matches
        if (a or b)
    }
    if eff_infill == {"0%"} or eff_infill == {"0"}:
        pat_ok = len(pat_claims) == 0
    else:
        pat_ok = bool(pat_claims) and (pat_claims == eff_patterns)
    report.add(
        "3mf_infill_pattern",
        "3mf_truth",
        "Effective infill pattern",
        ", ".join(sorted(pat_claims)) or "not stated",
        ", ".join(sorted(eff_patterns)),
        "PASS" if pat_ok else "FAIL",
        "" if pat_ok else f"Copy infill pattern {sorted(pat_claims)} != effective 3MF {sorted(eff_patterns)}",
        "Update infill pattern in Upload DOCX & MODEL_LISTING.md to match actual .3mf sparse_infill_pattern."
        if not pat_ok
        else "",
    )

    # 1E. Effective Brim Type & Width (Object override beats global no_brim!)
    all_eff_brim_widths: Set[float] = set()
    any_real_brim = False
    any_no_brim_obj = False
    brim_desc_parts: List[str] = []
    for t in parsed:
        s = t["summary"]
        bts = [b for b in s["effective_brim_types"] if b and b != "no_brim"]
        if any(b in ("outer_only", "outer_and_inner", "inner_only", "brim_outer_only") for b in bts):
            any_real_brim = True
            for bw in s["effective_brim_widths_mm"]:
                all_eff_brim_widths.add(round(bw, 2))
        if any((o.get("brim_type") or s["global_brim_type"]) == "no_brim" for o in t.get("objects", [])):
            any_no_brim_obj = True
        brim_desc_parts.append(
            f"{t['file']}: eff={s['effective_brim_types']} {s['effective_brim_widths_mm']}mm "
            f"(global={s['global_brim_type']} {s['global_brim_width']}mm)"
        )

    brim_claims = sorted(
        {
            round(float(x), 2)
            for x in re.findall(
                r"(\d+(?:\.\d+)?)\s*mm\s*(?:outer\s*(?:&|and|/)\s*inner|inner\s*(?:&|and|/)\s*outer|outer|inner)?\s*brim",
                mw_core_copy,
                re.I,
            )
        }
    )
    claims_brim_free = bool(re.search(r"\b(?:no\s+brim|brim[\s\-]*free|zero\s+brim)\b", mw_core_copy, re.I))

    if any_real_brim:
        # In multi-plate/multi-object kits where some parts legitimately have no_brim (e.g. Plate 2 headband),
        # mentioning "no brim" alongside the active brim width is valid!
        false_brim_free = claims_brim_free and not any_no_brim_obj
        brim_ok = (set(brim_claims) == all_eff_brim_widths) and not false_brim_free
        brim_note = ""
        if not brim_ok:
            brim_note = (
                f"Copy brim claims {brim_claims} (brim_free={claims_brim_free}, mixed_no_brim={any_no_brim_obj}) != "
                f"effective object/plate 3MF brim {sorted(all_eff_brim_widths)} mm"
            )
    else:
        brim_ok = len(brim_claims) == 0
        brim_note = "" if brim_ok else f"Copy claims {brim_claims} mm brim, but 3MF has no active brim"

    report.add(
        "3mf_effective_brim",
        "3mf_truth",
        "Effective brim (object override truth)",
        (", ".join(f"{b:g}mm" for b in brim_claims) or ("brim-free" if claims_brim_free else "omitted")),
        "; ".join(brim_desc_parts),
        "PASS" if brim_ok else "FAIL",
        brim_note,
        "Check per-object brim_type/brim_width in model_settings.config (overrides global no_brim!) and update copy."
        if not brim_ok
        else "",
    )

    # 1F. Effective Supports & Build-Plate-Only
    any_sup = any(t["summary"]["support_enabled"] for t in parsed)
    any_bpo = any(t["summary"]["support_bpo_enabled"] for t in parsed)
    sup_styles = {
        st.strip().lower()
        for t in parsed
        for st in t["summary"]["support_style"].split(",")
        if st.strip() and st.strip() != "?"
    }
    low_core = mw_core_copy.lower()
    if any_sup:
        sup_issues: List[str] = []
        # Check false "support-free" claim on the main model (exclude incidental phrases like "support-free strap/diffuser")
        for m_sf in re.finditer(r"(?:100%\s+)?(?:support[\s\-]*free|zero\s+supports?|no\s+supports?)", low_core):
            ctx = low_core[max(0, m_sf.start() - 50) : min(len(low_core), m_sf.end() + 50)]
            if not any(ok_w in ctx for ok_w in ("strap", "buckle", "diffuser", "backplate", "stand", "caddy", "optional", "plate 2", "plate 3", "plate 4")):
                sup_issues.append(f"Copy claims '{m_sf.group(0)}' while 3MF has enable_support=1")
                break
        if "tree_organic" not in sup_styles and "organic" in low_core and "tree" in low_core:
            # Make sure "organic" is actually describing supports, not "organic bark/roots"!
            if re.search(r"organic\s+tree\s+support|tree\s*\(?\s*organic\s*\)?\s*support|support[^\n]{0,25}organic", low_core):
                sup_issues.append(f"Copy claims organic tree supports, but 3MF style={sorted(sup_styles)}")
        if "tree_hybrid" not in sup_styles and re.search(r"tree\s+hybrid\s+support|hybrid\s+tree\s+support", low_core):
            sup_issues.append(f"Copy claims tree hybrid supports, but 3MF style={sorted(sup_styles)}")
        bpo_claimed = bool(re.search(r"build[\s\-]*plate[\s\-]*only|plate[\s\-]*only", low_core))
        if bpo_claimed and not any_bpo:
            sup_issues.append("Copy claims 'build plate only' supports, but 3MF support_on_build_plate_only=0")
        elif any_bpo and not bpo_claimed:
            sup_issues.append("3MF has support_on_build_plate_only=1 but copy omits 'build plate only'")
        report.add(
            "3mf_effective_supports",
            "3mf_truth",
            "Effective supports & build-plate-only",
            f"bpo_claimed={bpo_claimed}",
            f"enable_support=1, styles={sorted(sup_styles)}, bpo={any_bpo}",
            "PASS" if not sup_issues else "FAIL",
            "; ".join(sup_issues),
            "Match support type, style, and build-plate-only toggle in copy to real object/global .3mf settings."
            if sup_issues
            else "",
        )
    else:
        bad_sup_claim = bool(re.search(r"\btree\s+(?:hybrid|organic|auto)?\s*supports?\b", low_core))
        report.add(
            "3mf_effective_supports",
            "3mf_truth",
            "Effective supports & build-plate-only",
            "support-free" if not bad_sup_claim else "mentions tree supports",
            "enable_support=0 (support-free)",
            "PASS" if not bad_sup_claim else "FAIL",
            "" if not bad_sup_claim else "3MF has enable_support=0, but copy still describes tree supports",
            "Remove tree-support instructions from copy if profile is support-free." if bad_sup_claim else "",
        )

    # 1G. Unused Extra Filament Slots Detector
    # Catches the MakerWorld "displays 2 filaments on a 1-color model" bug!
    slot_fails: List[str] = []
    slot_warns: List[str] = []
    claims_single_color = bool(
        re.search(r"\b(?:single[\s\-]*filament|1[\s\-]*filament|single[\s\-]*color|1[\s\-]*color|no\s+ams\s+required)\b", low_core)
    )
    for t in parsed:
        s = t["summary"]
        unused = s["unused_filament_slots"]
        if not unused:
            continue
        si_used = s["slice_info_used_filaments"]
        # If slice_info confirms only 1 used filament, MakerWorld uses slice_info -> safe hygiene WARN only
        if si_used and len(si_used) == len(s["used_extruders"]):
            slot_warns.append(
                f"{t['file']}: {s['defined_filament_slots']} slots defined vs {len(s['used_extruders'])} used "
                f"(unused slots {unused}; slice_info locks {len(si_used)} active)"
            )
        elif len(unused) >= 2:
            # 2+ unused extra filament slots (e.g., 3 slots defined on a 1-color profile!) -> hard FAIL!
            slot_fails.append(
                f"{t['file']}: {s['defined_filament_slots']} filament slots defined ({s['distinct_defined_colors']} colors) "
                f"but only extruder(s) {s['used_extruders']} used (unused slots {unused})"
            )
        elif claims_single_color and (s["distinct_defined_filament_ids"] > 1 or s["distinct_defined_colors"] > 1):
            # Explicitly claims single-filament/1-color while defining 2 distinct filaments/colors without slice_info!
            slot_fails.append(
                f"{t['file']}: copy claims single-filament/1-color, but 3MF defines {s['defined_filament_slots']} distinct "
                f"filament slots (unused slot {unused}) with no single-filament slice_info lock -> MakerWorld may display '2 filaments'!"
            )
        else:
            slot_warns.append(
                f"{t['file']}: {s['defined_filament_slots']} filament slots defined, only extruder(s) {s['used_extruders']} used "
                f"(unused slot {unused} may display as 2-filament on MakerWorld)"
            )

    if slot_fails:
        report.add(
            "3mf_unused_filament_slots",
            "3mf_truth",
            "Unused extra filament slots",
            "Single-filament / active slots only",
            "; ".join(slot_fails),
            "FAIL",
            "; ".join(slot_fails),
            "Trim unused filament slots in project_settings.config (filament_type, filament_settings_id, filament_colour) to match used extruders.",
        )
    elif slot_warns:
        report.add(
            "3mf_unused_filament_slots",
            "3mf_truth",
            "Unused extra filament slots",
            "Active extruders only",
            "; ".join(slot_warns),
            "WARN",
            "; ".join(slot_warns),
            "Prune unused template filament slot 2 in pack_3mf so MakerWorld always shows 1 filament cleanly.",
        )
    else:
        report.add(
            "3mf_unused_filament_slots",
            "3mf_truth",
            "Unused extra filament slots",
            "Exact active slot count",
            ", ".join(f"{t['file']}: {t['summary']['defined_filament_slots']}def/{len(t['summary']['used_extruders'])}used" for t in parsed),
            "PASS",
        )

    return parsed


# ---------------------------------------------------------------------------
# Rule 2: True 3D Build-Volume + Brim Arithmetic Gate (A1 Mini / P2S / H2S)
# ---------------------------------------------------------------------------


def _printer_limits(name: str) -> Tuple[float, float, float]:
    low = name.lower().strip()
    for k, v in PRINTER_BUILD_VOLUMES.items():
        if k in low:
            return v
    return (256.0, 256.0, 256.0)


def _fits_bed_xy_z(
    dx: float,
    dy: float,
    dz: float,
    brim_mm: float,
    bed: Tuple[float, float, float],
    allow_diagonal: bool = False,
) -> Tuple[bool, str]:
    """Check whether part (dx, dy, dz) + 2*brim_mm on X & Y fits inside `bed=(bx, by, bz)`."""
    bx, by, bz = bed
    eff_x = dx + 2.0 * brim_mm
    eff_y = dy + 2.0 * brim_mm
    reasons: List[str] = []
    if dz > bz + 0.05:
        reasons.append(f"Z={dz:.2f}mm > {bz:.0f}mm")

    fits_ortho = (eff_x <= bx + 0.05 and eff_y <= by + 0.05) or (
        eff_y <= bx + 0.05 and eff_x <= by + 0.05
    )
    fits_diag = False
    if not fits_ortho and allow_diagonal:
        # Tightest diagonal bounding box on square/rect bed at 45 deg: (eff_x + eff_y) / sqrt(2) <= min(bx, by)
        proj = (eff_x + eff_y) / math.sqrt(2.0)
        fits_diag = proj <= min(bx, by) + 0.05

    if not fits_ortho and not fits_diag:
        reasons.append(
            f"XY+brim=({eff_x:.2f}x{eff_y:.2f}mm, brim={brim_mm:g}mmx2) > bed ({bx:.0f}x{by:.0f}mm)"
        )
    return (not reasons), "; ".join(reasons)


def _check_build_volume_suite(
    report: AuditReportV2,
    stls: List[Path],
    parsed_3mfs: List[Dict[str, Any]],
    mw_core_copy: str,
) -> List[Dict[str, Any]]:
    """Run Rule Suite 2: 3D STL + 3MF plate fit + brim-inclusive scaling arithmetic."""
    stl_stats = [fast_measure_stl(s) for s in stls]
    report.metrics["stl_count"] = len(stl_stats)

    # Determine bounding boxes to test against copy claims
    # Prefer STL dimensions, falling back to 3MF plate bboxes if no STLs staged
    candidate_dims: List[Tuple[str, Tuple[float, float, float]]] = [
        (s["file"], s["bbox_mm"]) for s in stl_stats
    ]
    if not candidate_dims:
        for t in parsed_3mfs:
            for pid, bb in t.get("plate_bboxes_mm", {}).items():
                candidate_dims.append((f"{t['file']}#P{pid}", bb))

    # Effective brim width for fit math (max active outer brim across profiles)
    max_brim_mm = max((t["summary"]["effective_brim_for_fit_mm"] for t in parsed_3mfs), default=0.0)

    # 2A. Check STL units & header sanity
    bad_units = [s["file"] for s in stl_stats if s["units_guess"] != "mm"]
    if bad_units:
        report.add(
            "stl_units_mm",
            "build_volume",
            "STL millimeter units",
            "All STLs in mm",
            f"Suspected meters: {bad_units}",
            "FAIL",
            f"STL extents <5 mm (likely meters instead of mm): {bad_units}",
            "Rescale affected STLs by 1000x to millimeters.",
        )

    # 2B. Check each .3mf plate against its target printer build volume (including 2*brim!)
    plate_fit_fails: List[str] = []
    has_a1m_profile = False
    for t in parsed_3mfs:
        s = t["summary"]
        is_a1m_file = bool(re.search(r"a1[\s_\-]*mini|a1m", t["file"], re.I)) or (
            "a1 mini" in s["printer_model"].lower()
        )
        bed = (180.0, 180.0, 180.0) if is_a1m_file else _printer_limits(s["printer_model"])
        brim = s["effective_brim_for_fit_mm"]
        all_plates_ok = True
        for pid, (dx, dy, dz) in t.get("plate_bboxes_mm", {}).items():
            ok_f, why_f = _fits_bed_xy_z(dx, dy, dz, brim, bed, allow_diagonal=False)
            if not ok_f:
                all_plates_ok = False
                plate_fit_fails.append(f"{t['file']} Plate {pid} vs {bed}: {why_f}")
        if is_a1m_file and all_plates_ok and t.get("plate_bboxes_mm"):
            has_a1m_profile = True

    report.add(
        "build_volume_plate_fit",
        "build_volume",
        "3MF plate 3D fit + brim",
        "All plates fit declared bed (X+2*brim, Y+2*brim, Z)",
        "All plates within bed bounds" if not plate_fit_fails else "; ".join(plate_fit_fails),
        "PASS" if not plate_fit_fails else "FAIL",
        "; ".join(plate_fit_fails),
        "Rearrange plate, reduce brim, or split oversized plate out of A1 Mini profile (never mix 256mm plate into A1 Mini 3MF)."
        if plate_fit_fails
        else "",
    )

    # 2C. Verify EVERY printer-fit & scaling-% claim in copy using true 3D + 2*brim math!
    math_fails: List[str] = []
    claims_checked: List[str] = []

    if candidate_dims:
        # Largest single part extents (for single-piece / main-part scaling verification)
        # Note: if multi-part kit, check the largest part by Z and largest by X/Y
        max_x = max(b[0] for _, b in candidate_dims)
        max_y = max(b[1] for _, b in candidate_dims)
        max_z = max(b[2] for _, b in candidate_dims)

        # Split copy into clauses so printer name & percentage stay semantically bound
        for clause in re.split(r"[;\n]+|(?<!\d)\.(?!\d)", mw_core_copy):
            cl = clause.strip()
            if not cl:
                continue
            low_cl = cl.lower()

            # Check A1 Mini claims (180x180x180)
            if re.search(r"\ba1\s*mini\b", low_cl):
                # Ignore negative statements ("not for A1 Mini", "does not fit A1 Mini", "too tall for A1 Mini", "exceeds A1 Mini")
                if re.search(r"\b(?:does\s+not\s+fit|won'?t\s+fit|not\s+fit|too\s+tall|too\s+large|cannot\s+fit|not\s+compatible|excludes?\s+a1\s*mini)\b", low_cl):
                    continue
                # Skip if copy explicitly says a dedicated A1 Mini profile is included AND that profile passed plate_fit!
                if has_a1m_profile and re.search(r"profile\s*2|12[\s\-]*plate|half[\s\-]*pack|solo\s+picker", low_cl):
                    claims_checked.append("A1 Mini via dedicated verified Profile 2")
                    continue

                allow_diag = "diagonal" in low_cl
                pct_matches = list(re.finditer(r"~?\s*(\d{2,3}(?:\.\d+)?)\s*%", cl))
                if pct_matches:
                    for pm in pct_matches:
                        pct = float(pm.group(1))
                        if pct < 20.0 or pct > 150.0:
                            continue
                        # Skip infill percentages ("15% gyroid") that happen to share a sentence
                        after = cl[pm.end() : pm.end() + 25].lower()
                        if re.match(r"\s*(?:gyroid|grid|cubic|rectilinear|lightning|infill|honeycomb)", after):
                            continue
                        scale = pct / 100.0
                        # Check EVERY part scaled by `scale` PLUS unscaled 2*brim_mm (slicer brim does not shrink with model scale!)
                        for name, (dx, dy, dz) in candidate_dims:
                            sx, sy, sz = dx * scale, dy * scale, dz * scale
                            ok_s, why_s = _fits_bed_xy_z(sx, sy, sz, max_brim_mm, (180.0, 180.0, 180.0), allow_diagonal=allow_diag)
                            if not ok_s:
                                math_fails.append(
                                    f"Impossible A1 Mini {pct:g}% claim on {name} ({dx}x{dy}x{dz}mm -> "
                                    f"{sx:.2f}x{sy:.2f}x{sz:.2f}mm + 2x{max_brim_mm:g}mm brim): {why_s}"
                                )
                                break
                        claims_checked.append(f"A1 Mini @ {pct:g}% (brim={max_brim_mm:g}mm)")
                elif re.search(r"\b(?:fits?\s+(?:on\s+)?(?:the\s+)?(?:bambu\s+lab\s+)?a1\s*mini|fits?\s+(?:every|all)\s+bambu|a1\s*mini\s*\(180)\b", low_cl):
                    # Full 100% A1 Mini fit claim (only if NOT saying "scale" or "requires scaling")
                    if not re.search(r"\b(?:scale|scaled|scaling|smaller)\b", low_cl) and not has_a1m_profile:
                        for name, (dx, dy, dz) in candidate_dims:
                            ok_s, why_s = _fits_bed_xy_z(dx, dy, dz, max_brim_mm, (180.0, 180.0, 180.0), allow_diagonal=allow_diag)
                            if not ok_s:
                                math_fails.append(
                                    f"Impossible 100% A1 Mini fit claim on {name} ({dx}x{dy}x{dz}mm + 2x{max_brim_mm:g}mm brim): {why_s}"
                                )
                                break
                        claims_checked.append(f"A1 Mini @ 100% (brim={max_brim_mm:g}mm)")

            # Also check 256mm bed printers (P2S / X1C / P1S / A1) full-scale upright claims
            if re.search(r"\b(?:256\s*[x×]\s*256|p2s|x1c|p1s)\b", low_cl) and re.search(r"\b100%\b|\bfull\s+scale\b|\bupright\b", low_cl):
                if not re.search(r"\b(?:does\s+not\s+fit|too\s+large|split|multi[\s\-]*part|assembled)\b", low_cl):
                    allow_diag = "diagonal" in low_cl
                    # When a verified 256mm-printer .3mf exists with plates, validate against its actual plates
                    # (so an alternate bonus H2S/H2D upright raw STL like MW_304B 01B_Upright doesn't false-positive!).
                    dims_for_256: List[Tuple[str, Tuple[float, float, float]]] = []
                    for t in parsed_3mfs:
                        if _printer_limits(t["summary"]["printer_model"]) == (256.0, 256.0, 256.0):
                            for pid, bb in t.get("plate_bboxes_mm", {}).items():
                                dims_for_256.append((f"{t['file']}#P{pid}", bb))
                    if not dims_for_256:
                        dims_for_256 = candidate_dims
                    for name, (dx, dy, dz) in dims_for_256:
                        ok_s, why_s = _fits_bed_xy_z(dx, dy, dz, max_brim_mm, (256.0, 256.0, 256.0), allow_diagonal=allow_diag)
                        if not ok_s:
                            math_fails.append(
                                f"Impossible 256mm bed 100% claim on {name} ({dx}x{dy}x{dz}mm + 2x{max_brim_mm:g}mm brim): {why_s}"
                            )
                            break

    report.add(
        "build_volume_brim_arithmetic",
        "build_volume",
        "3D build-volume + brim arithmetic",
        ", ".join(dict.fromkeys(claims_checked)) or "No A1 Mini scaling claims",
        f"max_part=({max((b[0] for _, b in candidate_dims), default=0):.1f}x"
        f"{max((b[1] for _, b in candidate_dims), default=0):.1f}x"
        f"{max((b[2] for _, b in candidate_dims), default=0):.1f}mm), brim={max_brim_mm:g}mm",
        "PASS" if not math_fails else "FAIL",
        "; ".join(math_fails),
        "Recompute scaling percentage against X+2*brim, Y+2*brim, AND Z <= 180.0 mm (or remove A1 Mini claim)."
        if math_fails
        else "",
    )
    return stl_stats


# ---------------------------------------------------------------------------
# Rule 3: Live Cross-Promo Link Validator
# ---------------------------------------------------------------------------


@dataclass
class CatalogIndex:
    live_by_id: Dict[str, str] = field(default_factory=dict)  # numeric MW ID -> canonical live URL
    live_by_folder: Dict[str, str] = field(default_factory=dict)  # folder_key -> canonical live URL
    live_by_code: Dict[str, str] = field(default_factory=dict)  # MW_48AL -> canonical live URL
    status_by_code: Dict[str, str] = field(default_factory=dict)  # MW_500 -> PRINTED+PHOTOGRAPHED / LIVE / etc.
    status_by_id: Dict[str, str] = field(default_factory=dict)  # numeric ID -> LIVE / WITHDRAWN / VERIFYING / etc.
    title_to_code: Dict[str, str] = field(default_factory=dict)  # normalized title keywords -> code
    stale_slugs: Dict[str, str] = field(default_factory=dict)  # old_url_norm -> canonical_live_url
    non_live_codes: Dict[str, str] = field(default_factory=dict)  # code -> reason (WITHDRAWN/SHELVED/DIRECT_WEB_ONLY/VERIFYING/UNPUBLISHED)
    live_collections: Dict[str, str] = field(default_factory=dict)  # collection_id -> canonical collection URL
    model_records: List[Dict[str, Any]] = field(default_factory=list)


def load_catalog_index(drive_root: Optional[Path] = None) -> CatalogIndex:
    """Load read-only live catalog truth from Drive JSON/MD sources."""
    dr = drive_root or find_drive_root()
    idx = CatalogIndex()
    idx.live_collections["45271324"] = GRIMDAD_COLLECTION_URL

    # 1. live_makerworld_links.json (canonical LIVE URLs & slugs!)
    ll_path = dr / "08_Instagram_Advertising_And_MakerWorld_Funnel" / "live_makerworld_links.json"
    if ll_path.is_file():
        ll_data = json.loads(ll_path.read_text("utf-8", "replace"))
        models_map = ll_data.get("models", ll_data) if isinstance(ll_data, dict) else {}
        if isinstance(models_map, dict):
            for folder_key, rec in models_map.items():
                if not isinstance(rec, dict):
                    continue
                url = str(rec.get("url", "")).strip()
                if not url:
                    continue
                norm = normalize_url(url)
                idx.live_by_folder[folder_key] = norm
                mid = extract_makerworld_model_id(norm)
                if mid:
                    idx.live_by_id[mid] = norm
                    idx.status_by_id[mid] = "LIVE"
                short_id = str(rec.get("short_id", "")).strip().upper()
                m_code = _MW_CODE_RE.search(folder_key)
                code = f"MW_{m_code.group(1).upper()}" if m_code else short_id
                if code:
                    idx.live_by_code[code] = norm
                    idx.status_by_code[code] = "LIVE"
                if short_id and short_id.startswith("MW_"):
                    idx.live_by_code[short_id] = norm
                    idx.status_by_code[short_id] = "LIVE"

    # 2. catalog_master.json (full catalog including unpublished / ready-to-publish / in-production!)
    cm_path = dr / "catalog_master.json"
    if cm_path.is_file():
        cm_data = json.loads(cm_path.read_text("utf-8", "replace"))
        for rec in cm_data.get("models", []):
            code = str(rec.get("code", "")).strip().upper()
            fid = str(rec.get("id", "")).strip()
            title = str(rec.get("title", "")).strip()
            pub = bool(rec.get("published_mw"))
            pstat = str(rec.get("publish_status") or "").strip().upper()
            url = str(rec.get("makerworld_url") or "").strip()
            stage = str(rec.get("stage") or "").strip().upper()
            idx.model_records.append(
                {
                    "code": code,
                    "folder": fid,
                    "title": title,
                    "published_mw": pub,
                    "publish_status": pstat,
                    "stage": stage,
                    "url": normalize_url(url) if url else "",
                }
            )
            if pub and url:
                norm = normalize_url(url)
                mid = extract_makerworld_model_id(norm)
                if code:
                    idx.live_by_code.setdefault(code, norm)
                    idx.status_by_code[code] = "LIVE"
                if fid:
                    idx.live_by_folder.setdefault(fid, norm)
                if mid:
                    idx.live_by_id.setdefault(mid, norm)
                    idx.status_by_id[mid] = "LIVE"
            else:
                reason = pstat if pstat in ("VERIFYING", "RESTRICTED", "WITHDRAWN", "DRAFT") else (stage or "UNPUBLISHED")
                if code and code not in idx.live_by_code:
                    idx.status_by_code[code] = reason
                    idx.non_live_codes[code] = reason

    # 3. MakerWorld_Publish_Log.md (detects superseded pre-GrimDad/pre-rename slugs & WITHDRAWN/VERIFYING!)
    pl_path = dr / "10_Muse_social_media_tracking" / "MakerWorld_Publish_Log.md"
    if pl_path.is_file():
        rows, _ = parse_makerworld_publish_log(pl_path)
        latest_by_id: Dict[str, Tuple[str, str]] = {}  # mid -> (status, norm_url)
        all_urls_by_id: Dict[str, Set[str]] = {}
        for r in rows:
            nu = normalize_url(r.url) if r.url else ""
            mid = extract_makerworld_model_id(nu) if nu else ""
            m_code = _MW_CODE_RE.search(r.folder_key)
            code = f"MW_{m_code.group(1).upper()}" if m_code else r.short_id.upper()
            if mid:
                all_urls_by_id.setdefault(mid, set()).add(nu)
                latest_by_id[mid] = (r.status, nu)
            if r.status == "LIVE" and nu:
                if code:
                    idx.live_by_code[code] = nu
                    idx.status_by_code[code] = "LIVE"
                    idx.non_live_codes.pop(code, None)
                if mid:
                    idx.live_by_id[mid] = nu
                    idx.status_by_id[mid] = "LIVE"
            elif r.status in ("WITHDRAWN", "RESTRICTED", "VERIFYING", "DRAFT"):
                # Don't overwrite LIVE if this is an in-place edit that later cleared
                if code and code not in idx.live_by_code:
                    idx.status_by_code[code] = r.status
                    idx.non_live_codes[code] = r.status
                if mid and mid not in idx.live_by_id:
                    idx.status_by_id[mid] = r.status

        # Mark any historical URL whose slug differs from the latest canonical LIVE URL as stale!
        for mid, urls in all_urls_by_id.items():
            canon = idx.live_by_id.get(mid)
            if canon:
                for u in urls:
                    if u != canon and "-" in u.rsplit("/", 1)[-1]:
                        idx.stale_slugs[u] = canon

    # 4. Known standing non-MakerWorld / withdrawn / shelved / direct-web-only codes from SHARED_STATE.md
    ss_path = dr / "11_Muse_Antigravity_Exchange" / "SHARED_STATE.md"
    if ss_path.is_file():
        ss_txt = ss_path.read_text("utf-8", "replace")
        for m in re.finditer(r"\|\s*`?(MW_\d+[A-Z]?)`?\s*\|[^|]+\|\s*`?(WITHDRAWN|SHELVED|DIRECT_WEB_ONLY|PRIVATE_GIFT)`?\s*\|", ss_txt):
            code, st = m.group(1).upper(), m.group(2).upper()
            if st != "PRIVATE_GIFT":  # MW_71 public listing is live; only private subfolder is private
                idx.non_live_codes[code] = st
                idx.status_by_code[code] = st
                idx.live_by_code.pop(code, None)

    return idx


def _extract_current_code(pkg_dir: Path) -> str:
    m = _MW_CODE_RE.search(pkg_dir.name)
    return f"MW_{m.group(1).upper()}" if m else pkg_dir.name.upper()


def _check_cross_promo_links_suite(
    report: AuditReportV2,
    pkg_dir: Path,
    mw_core_copy: str,
    stl_names: List[str],
    catalog: CatalogIndex,
) -> None:
    """Run Rule Suite 3: validate all MakerWorld URLs, MW_XXX refs, and 'matching X' cross-promos."""
    curr_code = _extract_current_code(pkg_dir)
    issues: List[str] = []
    checked_items: List[str] = []

    # 3A. Check all MakerWorld URLs in copy
    urls = sorted(set(re.findall(r"https?://(?:www\.)?makerworld\.com/[^\s\)\]>\"'`]+", mw_core_copy, re.I)))
    for raw_u in urls:
        u_clean = raw_u.rstrip(".,;:!)")
        nu = normalize_url(u_clean)
        # Skip profile root URL (`https://makerworld.com/en/@CosplayDad3D`)
        if "/@" in nu:
            checked_items.append(nu)
            continue
        # Check collection URLs (catch stale pre-GrimDad collection slug!)
        m_col = re.search(r"/collections/(\d+)(?:-([a-z0-9\-]+))?", nu, re.I)
        if m_col:
            cid = m_col.group(1)
            canon_col = catalog.live_collections.get(cid)
            if canon_col and nu != normalize_url(canon_col):
                issues.append(f"Stale collection slug {u_clean} (canonical live URL: {canon_col})")
            checked_items.append(u_clean)
            continue
        # Check model URLs
        mid = extract_makerworld_model_id(nu)
        if mid:
            checked_items.append(u_clean)
            if nu in catalog.stale_slugs:
                issues.append(f"Stale pre-retrofit/pre-rename MakerWorld slug {u_clean} -> use {catalog.stale_slugs[nu]}")
            elif mid in catalog.live_by_id:
                canon = catalog.live_by_id[mid]
                # If URL includes a slug that disagrees with canonical slug -> stale slug!
                slug_part = nu.rsplit("/", 1)[-1]
                canon_slug_part = canon.rsplit("/", 1)[-1]
                if "-" in slug_part and "-" in canon_slug_part and slug_part != canon_slug_part:
                    issues.append(f"Stale MakerWorld URL slug {u_clean} -> live slug is {canon}")
            else:
                st = catalog.status_by_id.get(mid, "NOT_FOUND_IN_LIVE_CATALOG")
                issues.append(f"MakerWorld URL {u_clean} is NOT LIVE (status={st})")

    # 3B. Check explicit cross-references to other MW_XXX model codes in promotional copy
    # Strip header/folder self-references and check other MW_XXX mentions
    for line in mw_core_copy.splitlines():
        low = line.lower()
        # Ignore internal filenames/folder metadata lines
        if any(k in low for k in ("model folder:", "saved profile:", "drive folder:", ".stl", ".3mf", ".pdf", "03_tripo")):
            continue
        # Strip series-band ranges like `MW_200–299` or `MW_500-599` (NOT individual model cross-links!)
        line_no_ranges = _MW_SERIES_RANGE_RE.sub(" ", line)
        for m in _MW_CODE_RE.finditer(line_no_ranges):
            ref_code = f"MW_{m.group(1).upper()}"
            if ref_code == curr_code or ref_code.startswith(curr_code + "_") or curr_code.startswith(ref_code + "_"):
                continue
            checked_items.append(ref_code)
            if ref_code not in catalog.live_by_code:
                reason = catalog.non_live_codes.get(ref_code, catalog.status_by_code.get(ref_code, "UNPUBLISHED"))
                issues.append(f"Copy references unpublished/non-live model {ref_code} (status={reason})")

    # 3C. Check natural-language "matching X" / "pairs directly with my X" cross-promo phrases!
    # Exclude internal parts that are included in THIS package (matching STL names / same-package accessories)
    local_part_words = set(re.findall(r"[a-z]{4,}", " ".join(stl_names + [pkg_dir.name]).lower()))
    promo_patterns = [
        r"(?:pairs?\s+(?:directly\s+)?with\s+(?:my|our|the)\s+)([^.!?\n;]{5,80})",
        r"(?:matching\s+(?:armor\s+piece|companion|set|series)?\s*[:|\-–]?\s*)([^.!?\n;]{5,80})",
        r"(?:check\s+out\s+(?:my|our)\s+(?:matching\s+)?)([^.!?\n;]{5,80})",
        r"(?:companion\s+(?:model|piece|listing|bracer|pauldron|ruin|lantern)\s*[:|\-–]?\s*)([^.!?\n;]{5,80})",
    ]
    # Build searchable index of OTHER models in catalog_master (live vs non-live)
    stop_words = {
        "cosplay", "model", "piece", "armor", "print", "plate", "edition", "series", "pack",
        "bambu", "makerworld", "with", "from", "your", "this", "that", "free", "mini",
        "prop", "style", "custom", "version", "matching", "directly", "pairs", "embercore",
    }
    other_models: List[Tuple[str, Set[str], bool, str]] = []
    for rec in catalog.model_records:
        rc = rec["code"]
        if not rc or rc == curr_code:
            continue
        toks = {
            w
            for w in re.findall(r"[a-z]{4,}", (rec["title"] + " " + rec["folder"].replace("_", " ")).lower())
            if w not in stop_words
        }
        if len(toks) >= 2:
            is_live = rc in catalog.live_by_code
            st = "LIVE" if is_live else catalog.non_live_codes.get(rc, rec.get("stage", "UNPUBLISHED"))
            other_models.append((rc, toks, is_live, st))

    for pat in promo_patterns:
        for m in re.finditer(pat, mw_core_copy, re.I):
            phrase = m.group(1).strip()
            # Filter out generic mechanical phrases ("matching 608 bearing", "matching fluted caddy", "matching STL")
            p_toks = {w for w in re.findall(r"[a-z]{4,}", phrase.lower()) if w not in stop_words}
            if len(p_toks) < 2:
                continue
            # If phrase clearly refers to an included part in THIS package (e.g. "Fluted 6-Coaster Caddy" in MW_265), skip!
            if p_toks <= local_part_words:
                continue
            # Find best matching OTHER catalog model
            best_match = None
            best_score = 0.0
            for rc, mtoks, is_live, st in other_models:
                overlap = p_toks & mtoks
                if len(overlap) < 2:
                    continue
                # Weight distinctive overlap (exclude words shared with current package name unless >=2 extra words match)
                score = len(overlap) / max(1.0, min(len(p_toks), len(mtoks)))
                # Require strong distinctive overlap (>=3 words OR >=2 words with high Jaccard/precision >=0.55)
                if (len(overlap) >= 3 or (len(overlap) >= 2 and score >= 0.55)) and score > best_score:
                    best_score = score
                    best_match = (rc, is_live, st, sorted(overlap))
            if best_match:
                rc, is_live, st, ov = best_match
                checked_items.append(f"phrase->{rc}({st})")
                if not is_live:
                    issues.append(
                        f"Cross-promo phrase '{phrase[:65]}' promotes {rc} (overlap={ov}), which is NOT LIVE (status={st})!"
                    )

    report.add(
        "cross_promo_live_links",
        "cross_promo",
        "Live cross-promo & slug validator",
        ", ".join(dict.fromkeys(checked_items)) or "No external cross-promo refs",
        "All referenced models/URLs verified LIVE with current slugs" if not issues else "; ".join(issues),
        "PASS" if not issues else "FAIL",
        "; ".join(issues),
        "Remove cross-promo lines for unpublished/shelved/direct-web-only models or update stale MakerWorld slugs to live canonical URLs."
        if issues
        else "",
    )


# ---------------------------------------------------------------------------
# Rule 4: Word Copy-Paste Rich-Text & BOM Integrity Inspector
# ---------------------------------------------------------------------------


def _extract_tags(text: str) -> List[str]:
    for pat in (
        r"(?im)^[\-\*\s]*Tags[^:\n]*:\s*`?([^`\n]+)`?",
        r"(?im)^Tags\s*\([^)]*\)\s*:\s*(.+)$",
        r"(?im)^\*?\s*Tags\s*\|\s*(.+)$",
    ):
        m = re.search(pat, text)
        if m:
            raw = m.group(1).strip().strip("`")
            return [t.strip() for t in raw.split(",") if t.strip()]
    return []


def _extract_category(text: str) -> str:
    for pat in (
        r"(?im)^[\-\*\s]*(?:MakerWorld\s+)?Category\s*[:|]\s*`?([^`|\n]+)`?",
    ):
        m = re.search(pat, text)
        if m:
            val = m.group(1).strip().strip("`")
            # Strip trailing parenthetical notes like "(verified live)"
            val = re.sub(r"\s*\([^)]*\)\s*$", "", val).strip()
            return val
    return ""


def _extract_titles(docx_text: str) -> List[str]:
    titles = re.findall(r"Option\s*\d+\s*\[[^\]]*\]\s*:\s*([^\n]+)", docx_text)
    if titles:
        # Split if multiple Option N crammed onto one table cell line
        out: List[str] = []
        for t in titles:
            for sub in re.split(r"\s+Option\s*\d+\s*\[[^\]]*\]\s*:\s*", t):
                s = sub.strip()
                if s:
                    out.append(s)
        return out
    return []


def _extract_bom_grams(text: str) -> List[float]:
    """Extract filament gram figures inside the BOM section (or material tables)."""
    grams: List[float] = []
    # Restrict to BOM section if present
    m = re.search(r"(?:bill\s+of\s+materials|\bBOM\b)(.{0,2200})", text, re.I | re.S)
    scope = m.group(1) if m else text
    for gm in re.finditer(r"~?\s*(\d+(?:\.\d+)?)\s*(?:g|grams)\b", scope, re.I):
        val = float(gm.group(1))
        if 1.0 <= val <= 5000.0:
            grams.append(val)
    return grams


def _check_docx_and_bom_suite(
    report: AuditReportV2,
    pkg_dir: Path,
    docx_path: Optional[Path],
    docx_data: Optional[Dict[str, Any]],
    md_text: str,
    parsed_3mfs: List[Dict[str, Any]],
) -> None:
    """Run Rule Suite 4: Word rich-text paste survival, BOM table & sync, tags, title, category, Exclusive."""
    is_mw5xx = bool(_MW5XX_RE.search(pkg_dir.name))

    if not docx_path or not docx_data:
        report.add(
            "docx_presence",
            "docx_bom",
            "Upload answers DOCX presence",
            "00_MAKERWORLD_UPLOAD_ANSWERS.docx present",
            "MISSING",
            "FAIL",
            "00_MAKERWORLD_UPLOAD_ANSWERS.docx missing from MakerWorld_Ready/",
            "Generate 00_MAKERWORLD_UPLOAD_ANSWERS.docx with rich-text copy block and BOM table.",
        )
        return

    docx_text = docx_data["text"]
    mw_core = docx_text + "\n\n" + md_text

    # 4A. Word Copy-Paste Rich-Text Formatting Check
    paras = docx_data["paragraphs"]
    in_copy = False
    found_markers = False
    bold_headings = 0
    real_list_items = 0
    plain_text_bullets: List[str] = []
    blank_spacers = 0
    spaced_paras = 0
    prose_paras = 0

    for p in paras:
        st = p["stripped"]
        low = st.lower()
        if "--- start copy ---" in low:
            in_copy = True
            found_markers = True
            continue
        if "--- end copy ---" in low:
            in_copy = False
            continue
        if not in_copy:
            continue
        if not st:
            blank_spacers += 1
            continue
        sname = p["style"].lower()
        is_list = ("list" in sname) or p["has_numpr"]
        is_heading = sname.startswith("heading") or p["all_bold"]
        if is_heading:
            bold_headings += 1
        if is_list:
            real_list_items += 1
        else:
            # Catch broken plain-text fake bullets/numbered lists that break on paste into MakerWorld!
            if re.match(r"^(?:[\-\*•▪▸►]|\d+[.)])\s+\S", st):
                plain_text_bullets.append(st[:45])
            prose_paras += 1
            if p["space_after_pt"] >= 4.0:
                spaced_paras += 1

    rt_issues: List[str] = []
    if not found_markers:
        rt_issues.append("Missing '--- START COPY ---' / '--- END COPY ---' copy-paste block markers")
    else:
        if bold_headings < 1:
            rt_issues.append("Missing real Word bold headings (Heading 2/3 or bold runs) inside START/END COPY")
        if real_list_items < 2:
            rt_issues.append(f"Only {real_list_items} real Word list item(s) inside START/END COPY (need >=2 List Bullet/Number)")
        if plain_text_bullets:
            rt_issues.append(
                f"Found {len(plain_text_bullets)} broken plain-text bullet/numbered lines (must use real Word List Bullet/Number): {plain_text_bullets[:2]}"
            )
        if prose_paras >= 2 and blank_spacers < 1 and spaced_paras < 1:
            rt_issues.append("Missing blank spacer paragraphs or paragraph spacing between prose blocks")

    report.add(
        "docx_richtext_paste",
        "docx_bom",
        "Word copy-paste rich-text integrity",
        "Real bold headings, real Word lists (0 fake bullets), paragraph spacing",
        f"headings={bold_headings}, real_lists={real_list_items}, plain_bullets={len(plain_text_bullets)}, spacers={blank_spacers}",
        "PASS" if not rt_issues else "FAIL",
        "; ".join(rt_issues),
        "Format Description block with real Word Heading styles, List Bullet/List Number styles, and explicit blank paragraphs between sections."
        if rt_issues
        else "",
    )

    # 4B. Real Word BOM Table + MODEL_LISTING.md Sync
    bom_tables: List[List[List[str]]] = []
    for tbl in docx_data["tables"]:
        if not tbl or len(tbl) < 2:
            continue
        hdr_join = " ".join(tbl[0]).lower()
        body_join = " ".join(" ".join(r) for r in tbl[1:]).lower()
        if any(k in hdr_join for k in ("material", "filament")) and any(
            k in hdr_join for k in ("quantity", "qty", "grams", "color")
        ):
            bom_tables.append(tbl)
        elif "hardware" in body_join and re.search(r"\d+\s*g\b", body_join):
            bom_tables.append(tbl)

    bom_issues: List[str] = []
    if not bom_tables:
        bom_issues.append("Upload DOCX missing a real Word BOM table (Material/Filament + Color + Quantity)")
    else:
        bom_tbl_text = "\n".join(" | ".join(r) for tbl in bom_tables for r in tbl)
        if not re.search(r"~?\d+(?:\.\d+)?\s*(?:g|grams)\b", bom_tbl_text, re.I):
            bom_issues.append("Upload DOCX BOM table missing filament gram quantities")
        if not re.search(r"\bhardware\b", bom_tbl_text, re.I):
            bom_issues.append("Upload DOCX BOM table missing explicit Hardware row (Hardware: NONE or exact counts)")

    if not md_text:
        bom_issues.append("MODEL_LISTING.md missing")
    else:
        has_md_bom = bool(re.search(r"(?:bill\s+of\s+materials|\bBOM\b)", md_text, re.I))
        has_md_tbl = bool(re.search(r"\|[^\n]*(?:filament|material)[^\n]*\|", md_text, re.I))
        has_md_g = bool(re.search(r"~?\d+(?:\.\d+)?\s*(?:g|grams)\b", md_text, re.I))
        has_md_hw = bool(
            re.search(
                r"hardware\s*[:|–\-]\s*`?none`?|\bhardware\b[^\n]{0,50}\b(?:none|0\s*pcs|m[2345]|screw|magnet|bearing|led|esp32)",
                md_text,
                re.I,
            )
        )
        if not (has_md_bom and has_md_tbl and has_md_g and has_md_hw):
            missing_md = [
                lbl
                for ok, lbl in (
                    (has_md_bom, "BOM header"),
                    (has_md_tbl, "Markdown BOM table"),
                    (has_md_g, "gram quantities"),
                    (has_md_hw, "Hardware row/line"),
                )
                if not ok
            ]
            bom_issues.append(f"MODEL_LISTING.md BOM incomplete: missing {', '.join(missing_md)}")

    # Cross-check DOCX vs MODEL_LISTING.md filament grams & filament family!
    if bom_tables and md_text:
        docx_bom_txt = "\n".join(" | ".join(r) for tbl in bom_tables for r in tbl)
        dx_g = _extract_bom_grams(docx_bom_txt)
        md_g = _extract_bom_grams(md_text)
        if dx_g and md_g:
            # Compare primary filament gram estimate (first figure or closest pair)
            best_rel_diff = min(abs(a - b) / max(1.0, b) for a in dx_g for b in md_g)
            best_abs_diff = min(abs(a - b) for a in dx_g for b in md_g)
            if best_rel_diff > 0.15 and best_abs_diff > 10.0:
                bom_issues.append(
                    f"BOM gram mismatch: DOCX={dx_g[:3]}g vs MODEL_LISTING.md={md_g[:3]}g"
                )
        # Cross-check .3mf primary filament type (PLA/PETG/TPU/ABS) appears in BOM table
        for t in parsed_3mfs:
            used_types = set(re.findall(r"E\d+:([A-Z0-9]+)", t["summary"]["filament"]))
            for ut in used_types:
                if ut != "?" and ut.lower() not in docx_bom_txt.lower():
                    bom_issues.append(f"3MF uses {ut} but Upload DOCX BOM table omits {ut}")

    report.add(
        "docx_bom_table_sync",
        "docx_bom",
        "Real Word BOM table & MODEL_LISTING sync",
        "Word BOM table + MODEL_LISTING BOM table + Hardware row + synced grams",
        f"docx_bom_tables={len(bom_tables)}, sync={'OK' if not bom_issues else 'MISMATCH'}",
        "PASS" if not bom_issues else "FAIL",
        "; ".join(bom_issues),
        "Ensure both 00_MAKERWORLD_UPLOAD_ANSWERS.docx (real Word table) and MODEL_LISTING.md carry identical filament name, color, grams, and Hardware row."
        if bom_issues
        else "",
    )

    # 4C. Title Length <= 50, Franchise Safety & GrimDad Suffix on MW_5XX
    titles = _extract_titles(docx_text)
    title_issues: List[str] = []
    if not titles:
        title_issues.append("No 'Option 1 [XX/50 ...]: <Title>' found in Upload DOCX")
    for t in titles:
        if len(t) > 50:
            title_issues.append(f"Title >50 chars ({len(t)}): {t!r}")
        for tok in BANNED_IP_TOKENS:
            if re.search(rf"(?<![a-z0-9]){re.escape(tok)}(?![a-z0-9])", t, re.I):
                title_issues.append(f"Banned IP token {tok!r} in title: {t!r}")
    if is_mw5xx:
        if not titles or not any(t.lower().endswith("| grimdad") for t in titles):
            title_issues.append("MW_5XX GrimDad title must end with '| GrimDad' (<=50 chars, brand last)")
        if any(re.search(r"\bby\s+grimdad\s*$", t, re.I) for t in titles):
            title_issues.append("MW_5XX title uses forbidden 'by GrimDad' instead of '| GrimDad'")

    report.add(
        "docx_title_rules",
        "docx_bom",
        "Title <=50 chars & brand formula",
        f"{len(titles)} title option(s)",
        (f"Primary='{titles[0]}' ({len(titles[0])}/50)" if titles else "MISSING"),
        "PASS" if not title_issues else "FAIL",
        "; ".join(title_issues),
        "Keep all MakerWorld title options <=50 characters (and end MW_5XX titles with ' | GrimDad')."
        if title_issues
        else "",
    )

    # 4D. Exact 10 Tags (no brand waste, no banned IP, synced DOCX==MD, grimdad on MW_5XX)
    tags_dx = _extract_tags(docx_text)
    tags_md = _extract_tags(md_text) if md_text else []
    tags = tags_dx or tags_md
    tag_issues: List[str] = []
    if len(tags) != 10:
        tag_issues.append(f"Found {len(tags)} tags (MakerWorld cap is exact 10)")
    low_tags = [t.lower() for t in tags]
    dups = sorted({t for t in tags if low_tags.count(t.lower()) > 1})
    if dups:
        tag_issues.append(f"Duplicate tags: {dups}")
    bw_hits = [t for t in tags if t.lower() in BRAND_WASTE_TAGS]
    if bw_hits:
        tag_issues.append(f"Brand-waste tags: {bw_hits}")
    ip_hits = [t for t in tags if any(re.search(rf"(?<![a-z0-9]){re.escape(b)}(?![a-z0-9])", t, re.I) for b in BANNED_IP_TOKENS)]
    if ip_hits:
        tag_issues.append(f"Banned IP tags: {ip_hits}")
    if tags_dx and tags_md and [t.lower() for t in tags_dx] != [t.lower() for t in tags_md]:
        tag_issues.append("DOCX tags != MODEL_LISTING.md tags")
    if is_mw5xx and "grimdad" not in low_tags:
        tag_issues.append("MW_5XX package missing required 'grimdad' tag in 10-tag list")

    report.add(
        "docx_tags_10",
        "docx_bom",
        "Exact 10 tags & GrimDad tag",
        f"{len(tags)}/10 tags",
        ", ".join(tags[:12]) or "MISSING",
        "PASS" if not tag_issues else "FAIL",
        "; ".join(tag_issues),
        "Set exactly 10 unique, IP-safe, non-brand-waste tags identically in Upload DOCX and MODEL_LISTING.md (include `grimdad` for MW_5XX)."
        if tag_issues
        else "",
    )

    # 4D-SEO. MakerWorld Search-First SEO Plugin (`cosplaydad.seo.seo_audit_plugin`)
    # Hard SEO contract breaks emit FAIL; full SEO score, grade & advisory hints populate `report.metrics["seo"]`.
    if titles:
        try:
            from cosplaydad.seo.seo_audit_plugin import run_seo_checks_v2

            has_a1m = any("a1m" in str(p.get("printer", "")).lower() or "a1 mini" in str(p.get("printer", "")).lower() for p in parsed_3mfs)
            seo_sub = AuditReportV2(package_path=report.package_path, package_name=report.package_name, platform=report.platform)
            run_seo_checks_v2(
                seo_sub,
                title=titles[0],
                tags=tags or None,
                description=docx_text[:4000],
                is_grimdad=is_mw5xx,
                has_a1_mini_profile=True if has_a1m else None,
                is_ip_safe_line=is_mw5xx,
                package_name=pkg_dir.name,
            )
            if "seo" in seo_sub.metrics:
                seo_meta = dict(seo_sub.metrics["seo"])
                seo_meta["advisory_warnings"] = [
                    {"rule_id": w.rule_id, "note": w.note, "remediation": w.remediation}
                    for w in seo_sub.warnings
                ]
                report.metrics["seo"] = seo_meta
            for f in seo_sub.fails:
                report.findings.append(f)
            if not seo_sub.fails and "seo" in seo_sub.metrics:
                sm = seo_sub.metrics["seo"]
                report.add(
                    "seo_search_first_summary",
                    "MakerWorld SEO",
                    "Search-first title, 10-tag & IP SEO check",
                    "<=50 char search-first title, 10 clean tags, IP-safe",
                    f"SEO {sm.get('score_0_100', 0)}/100 ({sm.get('grade', '?')}), {len(seo_sub.warnings)} advisory tip(s)",
                    "PASS",
                    "",
                )
        except Exception:
            pass

    # 4E. Exclusive OFF (Standing Kevin Dec 26 Rule!) & Category Live Whitelist
    excl_off = bool(re.search(r"exclusive[^:\n]{0,30}(?:=|:|\|)\s*off\b", mw_core, re.I))
    excl_on = bool(re.search(r"exclusive[^:\n]{0,30}(?:=|:|\|)\s*(?:on|yes|eligible)\b", mw_core, re.I))
    has_tripo = any(pkg_dir.glob("03_Tripo*")) or any(
        "tripo" in p.name.lower() or "meshy" in p.name.lower() for p in pkg_dir.iterdir()
    )
    aigc_yes = bool(re.search(r"aigc\s*=\s*yes|ai[\-\s]*generated\s*\(aigc\)\s*[:|]\s*yes", mw_core, re.I))
    excl_issues: List[str] = []
    if excl_on or not excl_off:
        excl_issues.append(
            f"MakerWorld Exclusive MUST be OFF always (Kevin Dec 26 ruling): found excl_off={excl_off}, excl_on={excl_on}"
        )
    if has_tripo and not aigc_yes:
        excl_issues.append("Tripo/AI base folder present on disk -> copy must state AIGC = YES")
    report.add(
        "docx_exclusive_off",
        "docx_bom",
        "Exclusive OFF & AIGC honesty",
        f"Exclusive=OFF:{excl_off}/ON:{excl_on}, AIGC=YES:{aigc_yes}",
        f"Tripo folder present={has_tripo}",
        "PASS" if not excl_issues else "FAIL",
        "; ".join(excl_issues),
        "Set Exclusive Model Program = OFF in both Upload DOCX and MODEL_LISTING.md (and AIGC = YES for Tripo-derived sculpts)."
        if excl_issues
        else "",
    )

    cat_dx = _extract_category(docx_text)
    cat_md = _extract_category(md_text) if md_text else ""
    cat_valid = cat_dx.lower() in VERIFIED_MW_CATEGORIES
    cat_sync = (not cat_md) or (cat_md.lower() == cat_dx.lower())
    cat_issues: List[str] = []
    if not cat_dx:
        cat_issues.append("Category missing from Upload DOCX")
    elif not cat_valid:
        cat_issues.append(f"Category {cat_dx!r} does NOT exist in live MakerWorld picker whitelist")
    if not cat_sync:
        cat_issues.append(f"DOCX category {cat_dx!r} != MODEL_LISTING.md category {cat_md!r}")
    report.add(
        "docx_live_category",
        "docx_bom",
        "Verified live MakerWorld category",
        cat_dx or "MISSING",
        f"in_live_whitelist={cat_valid}" + (f", md={cat_md!r}" if cat_md else ""),
        "PASS" if not cat_issues else "FAIL",
        "; ".join(cat_issues),
        "Use a verified live MakerWorld category (e.g. `Props & Cosplays > Costumes`, `Household > Decor`, `Miniatures > Architecture`)."
        if cat_issues
        else "",
    )

    # 4F. Boost Me & Print Profile Copy-Paste Fields
    # MakerWorld locks Boost Title to "Boost Me" (Dec 28, 2026 ruling): reject custom Boost Title values.
    has_boost_msg = bool(re.search(r"boost\s*(?:me)?\s*message\b", docx_text, re.I))
    custom_boost_titles: List[str] = []
    boost_msg_too_long: Optional[int] = None
    for p in paras:
        st = p["stripped"]
        m_bt = re.match(
            r"^[•\-*]?\s*boost\s*(?:me\s*)?title(?:\s*[\[\(][^\]\)]*[\]\)])*\s*[:\-—]\s*(.+)$",
            st,
            re.I,
        )
        if m_bt:
            val = re.sub(r"\s*[\(\[][^\)\]]*(?:fixed|locked|disabled|makerworld)[^\)\]]*[\)\]]\s*$", "", m_bt.group(1), flags=re.I).strip()
            val_clean = val.strip("`'\" ").lower()
            if val_clean != "boost me":
                custom_boost_titles.append(m_bt.group(1).strip()[:80])
        m_bm = re.match(
            r"^[•\-*]?\s*boost\s*(?:me\s*)?message(?:\s*[\[\(][^\]\)]*[\]\)])*\s*[:\-—]\s*(.+)$",
            st,
            re.I | re.S,
        )
        if m_bm and len(m_bm.group(1).strip()) > 500:
            boost_msg_too_long = len(m_bm.group(1).strip())
    for tbl in docx_data["tables"]:
        for row in tbl:
            if len(row) >= 2:
                k, v = row[0].strip(), row[1].strip()
                if re.match(r"^boost\s*(?:me\s*)?title\b", k, re.I):
                    val = re.sub(r"\s*[\(\[][^\)\]]*(?:fixed|locked|disabled|makerworld)[^\)\]]*[\)\]]\s*$", "", v, flags=re.I).strip()
                    if val.strip("`'\" ").lower() != "boost me":
                        custom_boost_titles.append(v[:80])
                elif re.match(r"^boost\s*(?:me\s*)?message\b", k, re.I) and len(v) > 500:
                    boost_msg_too_long = len(v)

    has_prof_copy = bool(re.search(r"print\s+profile\s+(?:name|description|title)", docx_text, re.I))
    bp_issues: List[str] = []
    if not has_boost_msg:
        bp_issues.append("Upload DOCX missing Boost Message copy (headline on line 1, <=500 chars)")
    if custom_boost_titles:
        bp_issues.append(
            f"Custom Boost Title disallowed (MakerWorld locks field to 'Boost Me'): {custom_boost_titles[0]!r}"
        )
    if boost_msg_too_long is not None:
        bp_issues.append(f"Boost Message exceeds 500 chars ({boost_msg_too_long}/500)")
    if not has_prof_copy:
        bp_issues.append("Upload DOCX missing Step 3 Print Profile Name/Description copy")
    report.add(
        "docx_boost_and_profile_copy",
        "docx_bom",
        "Boost Me & Print Profile copy fields",
        f"boost_msg={has_boost_msg}, custom_boost_title={bool(custom_boost_titles)}, profile_copy={has_prof_copy}",
        "Compliant" if not bp_issues else "; ".join(bp_issues),
        "PASS" if not bp_issues else "FAIL",
        "; ".join(bp_issues),
        "Set Boost Title to 'Boost Me' (fixed by MakerWorld), put the punchy headline as line 1 of Boost Message (<=500 chars), and include Print Profile Name/Description copy in 00_MAKERWORLD_UPLOAD_ANSWERS.docx."
        if bp_issues
        else "",
    )


# ---------------------------------------------------------------------------
# Rule 5: Cover & Gallery Optical Sanity Auditor (Pure Local CV)
# ---------------------------------------------------------------------------


def _dhash(im: Image.Image, hash_size: int = 8) -> np.ndarray:
    g = np.asarray(im.convert("L").resize((hash_size + 1, hash_size), Image.Resampling.LANCZOS), dtype=np.int16)
    return (g[:, 1:] > g[:, :-1]).flatten()


def _phash(im: Image.Image, size: int = 32, low: int = 8) -> np.ndarray:
    g = np.asarray(im.convert("L").resize((size, size), Image.Resampling.LANCZOS), dtype=np.float32)
    dct = cv2.dct(g)[:low, :low]
    flat = dct.flatten()[1:]
    return flat > np.median(flat)


def _orb_ransac_from_features(
    kp1: Any,
    d1: Any,
    kp2: Any,
    d2: Any,
) -> float:
    """Geometric viewpoint similarity from precomputed ORB keypoints/descriptors + RANSAC homography."""
    if d1 is None or d2 is None or len(kp1) < 12 or len(kp2) < 12:
        return 0.0
    bf = cv2.BFMatcher(cv2.NORM_HAMMING)
    matches = bf.knnMatch(d1, d2, k=2)
    good = [m for pair in matches if len(pair) == 2 for m, n in [pair] if m.distance < 0.75 * n.distance]
    if len(good) >= 10:
        pts1 = np.float32([kp1[m.queryIdx].pt for m in good]).reshape(-1, 1, 2)
        pts2 = np.float32([kp2[m.trainIdx].pt for m in good]).reshape(-1, 1, 2)
        _, mask = cv2.findHomography(pts1, pts2, cv2.RANSAC, 5.0)
        if mask is not None:
            return float(mask.sum()) / float(max(1, min(len(kp1), len(kp2))))
    return float(len(good)) / float(max(1, min(len(kp1), len(kp2)))) * 0.2


def _measure_cover_optical(img_path: Path) -> Dict[str, Any]:
    """
    Fast optical analysis of a MakerWorld Web/App cover:
      - Exact pixel dimensions (read from header BEFORE fast JPEG DCT draft decode!)
      - Multi-cue hero vertical height fraction (handles shadowed bronze/dark prints & light backdrops)
      - Safe-margin edge clipping / text bleed check
      - 120px thumbnail contrast (std, p95-p05, edge energy)
      - GrimDad bottom-left blue-only lockup metrics (blue %, warm/orange %, height %, obsidian band lum)
    """
    with Image.open(img_path) as raw_im:
        w, h = raw_im.size
        sw, sh = max(1, w // 4), max(1, h // 4)
        try:
            raw_im.draft("RGB", (sw, sh))
        except Exception:
            pass
        im_rgb = raw_im.convert("RGB")
        small = im_rgb.resize((sw, sh), Image.Resampling.LANCZOS) if im_rgb.size != (sw, sh) else im_rgb
        th_h = max(1, int(round(120 * h / float(w))))
        th_img = small.resize((120, th_h), Image.Resampling.LANCZOS)
    arr = np.asarray(small, dtype=np.float32)

    # Background median from corners / side borders (excluding bottom lockup band)
    border = np.concatenate(
        [
            arr[:8, : sw // 5].reshape(-1, 3),
            arr[:8, 4 * sw // 5 :].reshape(-1, 3),
            arr[sh // 3 : 2 * sh // 3, :8].reshape(-1, 3),
            arr[sh // 3 : 2 * sh // 3, -8:].reshape(-1, 3),
        ],
        axis=0,
    )
    bg_med = np.median(border, axis=0)
    bg_lum = float(0.299 * bg_med[0] + 0.587 * bg_med[1] + 0.114 * bg_med[2])
    dist = np.linalg.norm(arr - bg_med[None, None, :], axis=2)

    # Multi-cue hero mask:
    # 1. Color distance > adaptive threshold (18 for dark studio so shadowed bronze isn't lost, 24 for bright)
    thresh = 17.0 if bg_lum < 45.0 else 24.0
    fg_color = dist > thresh
    # 2. Exclude thin high-contrast pure-white/saturated text glyphs in top 22% if separated from hero
    gray = cv2.cvtColor(arr.astype(np.uint8), cv2.COLOR_RGB2GRAY)
    edges = cv2.Canny(gray, 35, 110) > 0
    fg_raw = (fg_color | cv2.dilate(edges.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)).astype(np.uint8) * 255
    # Close small internal dark holes on textured sculpts, then open to drop thin text/pills
    close_k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9))
    open_k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (11, 11))
    fg_closed = cv2.morphologyEx(fg_raw, cv2.MORPH_CLOSE, close_k)
    hero_mask = cv2.morphologyEx(fg_closed, cv2.MORPH_OPEN, open_k)

    # Select largest connected component (the hero product!) — ignore tiny pills/badges
    num_lbl, labels, stats, _ = cv2.connectedComponentsWithStats(hero_mask, connectivity=8)
    hero_h_frac = 0.0
    hero_w_frac = 0.0
    y0_frac, y1_frac = 0.0, 0.0
    if num_lbl > 1:
        areas = stats[1:, cv2.CC_STAT_AREA]
        # Keep main hero + any large secondary part (>=20% of largest, e.g. paired clips or 10pc scatter lineup)
        max_area = float(areas.max())
        keep = [i + 1 for i, a in enumerate(areas) if a >= max(max_area * 0.15, sw * sh * 0.015)]
        ys_all, xs_all = np.where(np.isin(labels, keep))
        if len(ys_all) > 0:
            y0, y1 = int(ys_all.min()), int(ys_all.max())
            x0, x1 = int(xs_all.min()), int(xs_all.max())
            hero_h_frac = (y1 - y0) / float(sh)
            hero_w_frac = (x1 - x0) / float(sw)
            y0_frac = y0 / float(sh)
            y1_frac = y1 / float(sh)

    # Safe-margin check on top/left/right 1.2% edge strip for clipped bright title text
    top_strip = arr[: max(2, int(sh * 0.012)), :]
    left_strip = arr[: int(sh * 0.30), : max(2, int(sw * 0.012))]
    right_strip = arr[: int(sh * 0.30), -max(2, int(sw * 0.012)) :]
    # Detect pure bright white title pixels bleeding right to the top/side bezel on dark covers
    text_bleed_top = float(((top_strip[..., 0] > 235) & (top_strip[..., 1] > 235) & (top_strip[..., 2] > 235)).mean()) if bg_lum < 80 else 0.0
    text_bleed_side = max(
        float(((left_strip[..., 0] > 235) & (left_strip[..., 1] > 235) & (left_strip[..., 2] > 235)).mean()),
        float(((right_strip[..., 0] > 235) & (right_strip[..., 1] > 235) & (right_strip[..., 2] > 235)).mean()),
    ) if bg_lum < 80 else 0.0

    # 120px Thumbnail Contrast & Sharpness Check (computed from already-downsampled `th_img`!)
    th = np.asarray(th_img, dtype=np.float32)
    th_lum = 0.299 * th[..., 0] + 0.587 * th[..., 1] + 0.114 * th[..., 2]
    th_std = float(th_lum.std())
    th_dyn = float(np.percentile(th_lum, 95) - np.percentile(th_lum, 5))
    th_lap = float(cv2.Laplacian(th_lum.astype(np.float32), cv2.CV_32F).var())

    # GrimDad Bottom-Left Lockup Optical Check (exact ROI from grimdad_lockup.py: x=2..34%, y=87..98.5%)
    bl_y0, bl_y1 = int(sh * 0.87), int(sh * 0.985)
    bl_x0, bl_x1 = int(sw * 0.015), int(sw * 0.35)
    roi = arr[bl_y0:bl_y1, bl_x0:bl_x1]
    r_c, g_c, b_c = roi[..., 0], roi[..., 1], roi[..., 2]
    bl_lum_arr = 0.299 * r_c + 0.587 * g_c + 0.114 * b_c
    blue_mask = (b_c > r_c + 15.0) & (b_c > 60.0)
    # Silver-ice byline/highlight pixels inside lockup
    ice_mask = blue_mask | ((b_c >= r_c + 5.0) & (bl_lum_arr > 120.0))
    warm_mask = (r_c > b_c + 35.0) & (r_c > 120.0) & (r_c > g_c * 1.12)

    lockup_h_frac = 0.0
    iys, _ = np.where(ice_mask)
    if len(iys) > 15:
        lockup_h_frac = (int(iys.max()) - int(iys.min()) + 1) / float(sh)

    return {
        "file": img_path.name,
        "size": (w, h),
        "bg_lum": round(bg_lum, 1),
        "hero_h_frac": round(hero_h_frac, 3),
        "hero_w_frac": round(hero_w_frac, 3),
        "y0_frac": round(y0_frac, 3),
        "y1_frac": round(y1_frac, 3),
        "text_bleed_top": round(text_bleed_top, 4),
        "text_bleed_side": round(text_bleed_side, 4),
        "th120_std": round(th_std, 1),
        "th120_dyn": round(th_dyn, 1),
        "th120_sharp": round(th_lap, 1),
        "bl_blue_pct": round(float(blue_mask.mean() * 100.0), 2),
        "bl_warm_pct": round(float(warm_mask.mean() * 100.0), 2),
        "bl_lum_mean": round(float(bl_lum_arr.mean()), 1),
        "bl_lockup_h_frac": round(lockup_h_frac, 4),
    }


def _select_canonical_cover(mwr: Path, prefix: str) -> Optional[Path]:
    """Select the canonical cover (preferring latest non-alt/updated file if multiple exist)."""
    cands = sorted(p for p in mwr.glob(f"{prefix}*.jpg") if p.is_file())
    if not cands:
        cands = sorted(p for p in mwr.glob(f"{prefix}*.png") if p.is_file())
    if not cands:
        return None
    # If renamed/retrofitted cover exists alongside base cover (e.g. *_FreakCircus.jpg, *_GrimDad.jpg), prefer it
    preferred = [c for c in cands if any(k in c.name.lower() for k in ("grimdad", "freakcircus", "v2", "retrofit"))]
    return preferred[-1] if preferred else cands[0]


def _check_optical_suite(report: AuditReportV2, pkg_dir: Path, mwr: Path) -> None:
    """Run Rule Suite 5: Covers, Hero height, GrimDad blue lockup, 120px contrast, Real photo viewpoints."""
    is_mw5xx = bool(_MW5XX_RE.search(pkg_dir.name))
    web_cov = _select_canonical_cover(mwr, "01_Cover_Web")
    app_cov = _select_canonical_cover(mwr, "02_Cover_App")

    web_m = _measure_cover_optical(web_cov) if web_cov else None
    app_m = _measure_cover_optical(app_cov) if app_cov else None
    report.metrics["covers"] = {"web": web_m, "app": app_m}

    # 5A. Exact Cover Dimensions (Web 2400x1800, App 1800x2400)
    w_sz = web_m["size"] if web_m else None
    a_sz = app_m["size"] if app_m else None
    dim_ok = (w_sz == (2400, 1800)) and (a_sz == (1800, 2400))
    report.add(
        "cover_dimensions",
        "optical",
        "Web 2400x1800 & App 1800x2400 covers",
        "Web=(2400, 1800), App=(1800, 2400)",
        f"Web={w_sz} ({web_m['file'] if web_m else 'MISSING'}), App={a_sz} ({app_m['file'] if app_m else 'MISSING'})",
        "PASS" if dim_ok else "FAIL",
        "" if dim_ok else "Web cover must be exact 2400x1800 and App cover exact 1800x2400",
        "Regenerate covers via cover_style_engine at exact 2400x1800 (4:3) and 1800x2400 (3:4)." if not dim_ok else "",
    )

    # 5B. Hero Height Framing & Title Safe-Margin Clearance
    hero_fails: List[str] = []
    hero_warns: List[str] = []
    for label, m in (("Web", web_m), ("App", app_m)):
        if not m:
            continue
        hh = m["hero_h_frac"]
        if hh < 0.55:
            hero_fails.append(f"{label} hero severely undersized ({hh*100:.1f}% < 55%; target 75-85%)")
        elif hh < 0.68:
            hero_warns.append(f"{label} hero below target band ({hh*100:.1f}%; target 75-85%)")
        if m["text_bleed_top"] > 0.04 or m["text_bleed_side"] > 0.04:
            hero_fails.append(
                f"{label} title/header text clips frame safe margin (top_bleed={m['text_bleed_top']*100:.1f}%, side_bleed={m['text_bleed_side']*100:.1f}%)"
            )
    hero_summary = ", ".join(
        f"{lbl}={m['hero_h_frac']*100:.1f}%" for lbl, m in (("Web", web_m), ("App", app_m)) if m
    )
    report.add(
        "cover_hero_framing",
        "optical",
        "Cover hero height & safe-margin clearance",
        "Hero 75-85% frame height, zero title edge clipping",
        hero_summary or "No covers",
        "FAIL" if hero_fails else ("WARN" if hero_warns else ("PASS" if (web_m or app_m) else "FAIL")),
        "; ".join(hero_fails + hero_warns),
        "Reframe hero product to fill 75-85% of frame height with >=2% safe title margins."
        if (hero_fails or hero_warns)
        else "",
    )

    # 5C. 120px Thumbnail Contrast & Legibility
    th_fails: List[str] = []
    for label, m in (("Web", web_m), ("App", app_m)):
        if not m:
            continue
        if m["th120_std"] < 18.0 or m["th120_dyn"] < 65.0:
            th_fails.append(
                f"{label} 120px thumbnail low contrast (std={m['th120_std']}, p95-p05={m['th120_dyn']})"
            )
        if m["th120_sharp"] < 40.0:
            th_fails.append(f"{label} 120px thumbnail too blurry/flat (lap_var={m['th120_sharp']})")
    th_summary = ", ".join(
        f"{lbl}(std={m['th120_std']},dyn={m['th120_dyn']},sharp={m['th120_sharp']})"
        for lbl, m in (("Web", web_m), ("App", app_m))
        if m
    )
    report.add(
        "cover_120px_contrast",
        "optical",
        "120px thumbnail contrast & sharpness",
        "std>=18, p95-p05>=65, sharp>=40 at 120px",
        th_summary or "No covers",
        "PASS" if (not th_fails and (web_m or app_m)) else "FAIL",
        "; ".join(th_fails),
        "Boost foreground/background lighting contrast and title size so cover reads crisply at 120px thumbnail."
        if th_fails
        else "",
    )

    # 5D. GrimDad 8.8% Blue-Only Bottom-Left Lockup Check (Enforced on MW_5XX!)
    if is_mw5xx:
        gd_fails: List[str] = []
        for label, m in (("Web", web_m), ("App", app_m)):
            if not m:
                continue
            if m["bl_warm_pct"] > 0.8:
                gd_fails.append(
                    f"{label} cover has {m['bl_warm_pct']:.2f}% warm/orange pixels in bottom-left lockup zone (GrimDad must be ICE BLUE ONLY, zero orange!)"
                )
            min_blue = 5.0 if label == "Web" else 8.0
            if m["bl_blue_pct"] < min_blue:
                gd_fails.append(
                    f"{label} cover missing approved GrimDad ice-blue bottom-left lockup (bl_blue={m['bl_blue_pct']:.2f}% < {min_blue}%)"
                )
            lh_f = m["bl_lockup_h_frac"]
            if m["bl_blue_pct"] >= min_blue and not (0.062 <= lh_f <= 0.108):
                gd_fails.append(
                    f"{label} GrimDad lockup height={lh_f*100:.1f}% outside approved 7-9% (target 8.8%) band"
                )
            if m["bl_lum_mean"] > 85.0:
                gd_fails.append(
                    f"{label} GrimDad bottom-left band too bright (lum={m['bl_lum_mean']}) — needs obsidian dark gradient backing"
                )
        gd_val = ", ".join(
            f"{lbl}(blue={m['bl_blue_pct']}%,warm={m['bl_warm_pct']}%,h={m['bl_lockup_h_frac']*100:.1f}%)"
            for lbl, m in (("Web", web_m), ("App", app_m))
            if m
        )
        report.add(
            "cover_grimdad_lockup",
            "optical",
            "GrimDad 8.8% blue-only bottom-left lockup",
            "Ice-blue lockup (7-9% h), 0% warm/orange pixels, dark gradient band",
            gd_val or "No covers",
            "PASS" if (not gd_fails and (web_m or app_m)) else "FAIL",
            "; ".join(gd_fails),
            "Apply canonical GrimDad lockup via `cosplaydad.media.grimdad_lockup.apply_grimdad_cover_lockup()` (8.8%, blue-only, zero orange)."
            if gd_fails
            else "",
        )

    # 5E. Real Print Photos: >= 4 Upright Photos Across >= 3 Distinct Viewpoints
    real_photos = sorted(
        p
        for p in mwr.iterdir()
        if p.is_file() and re.match(r"^0[345][a-z]?_RealLife_", p.name, re.I)
    )
    if len(real_photos) < 4:
        report.add(
            "gallery_real_photo_viewpoints",
            "optical",
            "Real print photos & viewpoint diversity",
            ">=4 upright real photos spanning >=3 distinct angles",
            f"Only {len(real_photos)} real photo(s): {[p.name for p in real_photos]}",
            "FAIL",
            f"Only {len(real_photos)} real-life print photos found (need 4-5 spanning >=3 distinct viewpoints)",
            "Shoot and stage >=4 upright real print photos from >=3 distinct angles (build-plate and raw shots count!).",
        )
        return

    # Check EXIF orientation & fast-load photos using JPEG DCT draft decode!
    exif_rot_issues: List[str] = []
    imgs: List[Image.Image] = []
    for p in real_photos:
        with Image.open(p) as raw_im:
            exif = raw_im.getexif()
            orient = exif.get(274, 1) if exif else 1
            if orient in (3, 6, 8):
                exif_rot_issues.append(f"{p.name} has un-baked EXIF orientation={orient}")
            try:
                raw_im.draft("RGB", (480, 480))
            except Exception:
                pass
            imgs.append(ImageOps.exif_transpose(raw_im).convert("RGB"))

    # Pairwise viewpoint clustering with ONCE-PER-PHOTO precomputed ORB features (4x faster!)
    n = len(imgs)
    dhs = [_dhash(im) for im in imgs]
    phs = [_phash(im) for im in imgs]
    small_arrs = [np.asarray(im.resize((128, 96), Image.Resampling.BILINEAR), dtype=np.float32) for im in imgs]
    orb = cv2.ORB_create(450)
    orb_feats = [
        orb.detectAndCompute(
            np.asarray(im.convert("L").resize((400, 300), Image.Resampling.BILINEAR)),
            None,
        )
        for im in imgs
    ]

    parent = list(range(n))

    def _find(x: int) -> int:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def _union(a: int, b: int) -> None:
        ra, rb = _find(a), _find(b)
        if ra != rb:
            parent[rb] = ra

    dup_pairs: List[str] = []
    max_orb_seen = 0.0
    for i in range(n):
        for j in range(i + 1, n):
            dh_d = int((dhs[i] != dhs[j]).sum())
            ph_d = int((phs[i] != phs[j]).sum())
            mad = float(np.abs(small_arrs[i] - small_arrs[j]).mean())
            orb_r = _orb_ransac_from_features(orb_feats[i][0], orb_feats[i][1], orb_feats[j][0], orb_feats[j][1])
            max_orb_seen = max(max_orb_seen, orb_r)

            is_near_dup = (
                (orb_r >= 0.25)
                or (mad < 9.0)
                or (dh_d <= 4 and ph_d <= 6 and orb_r >= 0.18)
            )
            if is_near_dup:
                _union(i, j)
                dup_pairs.append(
                    f"{real_photos[i].name}~{real_photos[j].name} (orb={orb_r:.2f},dh={dh_d},ph={ph_d},mad={mad:.1f})"
                )

    clusters = len({_find(i) for i in range(n)})
    report.metrics["real_photos"] = {
        "count": n,
        "distinct_viewpoints": clusters,
        "max_orb_inlier_ratio": round(max_orb_seen, 3),
        "near_dup_pairs": dup_pairs,
        "exif_rot_issues": exif_rot_issues,
    }

    vp_issues: List[str] = []
    if exif_rot_issues:
        vp_issues.append(f"Un-baked EXIF rotation (may display sideways): {exif_rot_issues}")
    if clusters < 3:
        vp_issues.append(
            f"Only {clusters} distinct viewpoint cluster(s) across {n} photos (need >=3)! Near-duplicates: {dup_pairs}"
        )
    report.add(
        "gallery_real_photo_viewpoints",
        "optical",
        "Real print photos & viewpoint diversity",
        ">=4 upright photos across >=3 genuinely distinct angles",
        f"{n} photos -> {clusters} distinct viewpoint cluster(s) (max_orb={max_orb_seen:.3f})",
        "PASS" if not vp_issues else "FAIL",
        "; ".join(vp_issues),
        "Replace near-duplicate poses with genuinely distinct camera angles (e.g. front, 3/4, side/interior, build-plate) and bake EXIF rotation."
        if vp_issues
        else "",
    )


# ---------------------------------------------------------------------------
# Rule 6: VelvetCaliper / CosplayDad Firewall & Terrain SOP Gate
# ---------------------------------------------------------------------------


def _check_firewall_and_terrain_sop(
    report: AuditReportV2,
    pkg_dir: Path,
    mwr: Path,
    all_copy: str,
    stls: List[Path],
    parsed_3mfs: List[Dict[str, Any]],
) -> None:
    """Run Rule Suite 6 for CosplayDad3D / MakerWorld packages."""
    is_mw5xx = bool(_MW5XX_RE.search(pkg_dir.name))

    # 6A. CosplayDad -> VelvetCaliper Firewall (zero Nora / Cults3D leaks!)
    fw_leaks: List[str] = []
    low_copy = all_copy.lower()
    for tok in COSPLAYDAD_FORBIDDEN_NORA_LEAKS:
        if re.search(rf"(?<![a-z0-9]){re.escape(tok)}(?![a-z0-9])", low_copy):
            fw_leaks.append(f"copy:{tok}")
    for p in mwr.rglob("*"):
        plow = p.name.lower()
        for tok in COSPLAYDAD_FORBIDDEN_NORA_LEAKS:
            if tok in plow:
                fw_leaks.append(f"file:{p.name}:{tok}")

    report.add(
        "brand_firewall_cosplaydad",
        "firewall_sop",
        "CosplayDad / VelvetCaliper firewall",
        "Zero VelvetCaliper / Nora / Cults3D leaks",
        "0 cross-brand leaks" if not fw_leaks else f"LEAKS: {fw_leaks}",
        "PASS" if not fw_leaks else "FAIL",
        "; ".join(fw_leaks),
        "Scrub all VelvetCaliper / Cults3D / Nora references — brands are strictly firewalled."
        if fw_leaks
        else "",
    )

    # 6B. Terrain SOP Gate for MW_5XX packages (MUSE_TERRAIN_PACK_UPLOAD_SOP.md)
    if not is_mw5xx:
        return

    sop_issues: List[str] = []
    # Check ZERO Individual_Single_Piece_3MFs inside MakerWorld_Ready/
    indiv_hits = [
        str(p.relative_to(mwr))
        for p in mwr.rglob("*")
        if "individual_single_piece" in p.name.lower()
        or (p.is_file() and p.suffix.lower() == ".3mf" and re.search(r"(?:^|_)solo_|single_piece", p.name, re.I) and "12plate" not in p.name.lower() and "picker" not in p.name.lower())
    ]
    if indiv_hits:
        sop_issues.append(f"Forbidden Individual_Single_Piece_3MFs in MakerWorld_Ready/: {indiv_hits}")

    # Scatter pack 2-profile SOP (1 full-bed 256mm + 1 A1 Mini multi-plate solo picker)
    is_scatter_pack = ("scatter" in pkg_dir.name.lower()) or (len(stls) >= 5)
    if is_scatter_pack:
        if len(parsed_3mfs) < 2:
            sop_issues.append(
                f"MW_5XX scatter pack requires 2 .3mf profiles (Full Bed 256mm + A1 Mini Solo Picker), found {len(parsed_3mfs)}"
            )
        else:
            has_a1m_prof = False
            for t in parsed_3mfs:
                is_a1m = bool(re.search(r"a1[\s_\-]*mini|a1m|solo", t["file"], re.I))
                if is_a1m:
                    has_a1m_prof = True
                    # Guardrail #1: EVERY plate in A1 Mini .3mf must fit <= 180x180x180!
                    brim = t["summary"]["effective_brim_for_fit_mm"]
                    for pid, (dx, dy, dz) in t.get("plate_bboxes_mm", {}).items():
                        ok_f, why_f = _fits_bed_xy_z(dx, dy, dz, brim, (180.0, 180.0, 180.0))
                        if not ok_f:
                            sop_issues.append(
                                f"SOP Guardrail #1 violation: A1 Mini profile {t['file']} Plate {pid} exceeds 180mm ({why_f})"
                            )
            if not has_a1m_prof:
                sop_issues.append("MW_5XX scatter pack missing dedicated A1 Mini & Solo Picker .3mf profile")

    # Terrain IP red-list scan across copy + 3MF object names
    ip_targets = all_copy + "\n" + "\n".join(
        o["name"] for t in parsed_3mfs for o in t.get("objects", [])
    )
    terrain_ip_hits = [
        tok
        for tok in TERRAIN_IP_REDLIST
        if re.search(rf"(?<![a-z0-9]){re.escape(tok)}(?![a-z0-9])", ip_targets, re.I)
    ]
    if terrain_ip_hits:
        sop_issues.append(f"Terrain IP red-list terms detected: {sorted(set(terrain_ip_hits))}")

    # GrimDad brand boilerplate check (header + GrimDad Tabletop collection footer)
    if "grimdad" not in low_copy:
        sop_issues.append("Missing GrimDad brand header boilerplate in copy")
    if GRIMDAD_COLLECTION_URL.lower() not in low_copy:
        sop_issues.append(f"Missing GrimDad Tabletop collection cross-link ({GRIMDAD_COLLECTION_URL})")

    report.add(
        "terrain_sop_mw5xx",
        "firewall_sop",
        "MW_5XX Terrain SOP & GrimDad compliance",
        "No Individual_Single_Piece_3MFs, 2-profile A1 Mini SOP, IP-clean, GrimDad collection link",
        "Compliant" if not sop_issues else "; ".join(sop_issues),
        "PASS" if not sop_issues else "FAIL",
        "; ".join(sop_issues),
        "Follow MUSE_TERRAIN_PACK_UPLOAD_SOP.md & GRIMDAD_BRAND_SHEET.md: remove solo 3MFs, ship 2 clean profiles, keep IP clean, include GrimDad boilerplate & collection link."
        if sop_issues
        else "",
    )

    # 6C. Full 375+-token GrimDad IP Firewall + .3mf Object Scan + Optional Tier T/D QA
    from cosplaydad.publishing.grimdad_ip_firewall import run_grimdad_audit_v2_plugin

    run_grimdad_audit_v2_plugin(
        report=report,
        pkg_dir=pkg_dir,
        mwr=mwr,
        all_copy=all_copy,
        stls=stls,
        parsed_3mfs=parsed_3mfs,
    )


# ---------------------------------------------------------------------------
# Public Entrypoints: MakerWorld v2 & VelvetCaliper Cults3D v2
# ---------------------------------------------------------------------------


def audit_package_v2(
    pkg_dir: Path,
    *,
    drive_root: Optional[Path] = None,
    catalog: Optional[CatalogIndex] = None,
) -> AuditReportV2:
    """
    Run the full Cooper-Proof Pre-Handoff Reality Audit v2 on a MakerWorld package.
    100% READ-ONLY — never creates, edits, or deletes any file on disk or Drive.
    """
    t0 = time.perf_counter()
    pkg_dir = Path(pkg_dir)
    report = AuditReportV2(
        package_path=str(pkg_dir),
        package_name=pkg_dir.name,
        platform="MakerWorld",
    )

    mwr = pkg_dir / "MakerWorld_Ready"
    if not mwr.is_dir():
        report.add(
            "mwr_folder",
            "structure",
            "MakerWorld_Ready folder",
            "Expected MakerWorld_Ready/",
            "MISSING",
            "FAIL",
            "MakerWorld_Ready/ folder does not exist",
            "Build the MakerWorld_Ready/ package first.",
        )
        report.elapsed_sec = time.perf_counter() - t0
        return report

    # Load copy files (strictly read-only)
    docx_path = mwr / "00_MAKERWORLD_UPLOAD_ANSWERS.docx"
    docx_data = read_docx_full(docx_path) if docx_path.is_file() else None
    ml_path = pkg_dir / "MODEL_LISTING.md"
    md_text = ml_path.read_text("utf-8", "replace") if ml_path.is_file() else ""

    extra_copy_parts: List[str] = []
    for sub in (
        pkg_dir / "Facebook_And_Community_Ready" / "00_FACEBOOK_GROUP_BRAG_GUIDE.docx",
        pkg_dir / "Instagram_Ready" / "00_INSTAGRAM_POST_AND_AD_INSTRUCTIONS.docx",
    ):
        if sub.is_file():
            try:
                extra_copy_parts.append(read_docx_full(sub)["text"])
            except Exception:
                pass

    mw_core_copy = "\n\n".join(x for x in (docx_data["text"] if docx_data else "", md_text) if x)
    all_copy = "\n\n".join([mw_core_copy] + extra_copy_parts)

    tmfs = sorted(mwr.glob("*.3mf"))
    stls = sorted(mwr.glob("*.stl"))

    # Load live catalog index if not provided
    cat = catalog if catalog is not None else load_catalog_index(drive_root=drive_root)

    # Execute all 6 plugin rule suites + cross-file consistency sweep
    parsed_3mfs = _check_3mf_suite(report, tmfs, mw_core_copy, all_copy)
    stl_stats = _check_build_volume_suite(report, stls, parsed_3mfs, mw_core_copy)
    _check_cross_promo_links_suite(report, pkg_dir, mw_core_copy, [s["file"] for s in stl_stats], cat)
    _check_docx_and_bom_suite(report, pkg_dir, docx_path if docx_path.is_file() else None, docx_data, md_text, parsed_3mfs)
    _check_optical_suite(report, pkg_dir, mwr)
    _check_firewall_and_terrain_sop(report, pkg_dir, mwr, all_copy, stls, parsed_3mfs)

    # Cross-file consistency sweep (garbled strings, Flinn/Flins drift, missing FB/IG media refs)
    cf_issues: List[str] = []
    if re.search(r"layers\s*\|[^\n]{0,40}layers", all_copy, re.I):
        cf_issues.append("Garbled duplicated 'layers | ... layers' string in copy")
    if re.search(r"\bflinn\b", all_copy, re.I) and re.search(r"\bflins\b", all_copy, re.I):
        cf_issues.append("Inconsistent spelling 'Flinn' vs 'Flins' across package files")
    fbr = pkg_dir / "Facebook_And_Community_Ready"
    fb_docx = fbr / "00_FACEBOOK_GROUP_BRAG_GUIDE.docx"
    if fbr.is_dir() and fb_docx.is_file():
        fb_txt = read_docx_full(fb_docx)["text"]
        for fn in sorted(set(re.findall(r"(0\d_FB_[A-Za-z0-9_]+\.(?:jpg|png|mp4))", fb_txt))):
            if not (fbr / fn).is_file():
                cf_issues.append(f"FB guide references missing media file: {fn}")
    igr = pkg_dir / "Instagram_Ready"
    ig_docx = igr / "00_INSTAGRAM_POST_AND_AD_INSTRUCTIONS.docx"
    if igr.is_dir() and ig_docx.is_file():
        ig_txt = read_docx_full(ig_docx)["text"]
        for fn in sorted(set(re.findall(r"(0\d_IG_[A-Za-z0-9_]+\.(?:jpg|png|mp4))", ig_txt))):
            if not (igr / fn).is_file():
                cf_issues.append(f"IG guide references missing media file: {fn}")
    report.add(
        "cross_file_consistency",
        "firewall_sop",
        "Cross-file text & media reference integrity",
        "Zero garbled copy, consistent spelling, all FB/IG referenced slides exist",
        "Clean" if not cf_issues else "; ".join(cf_issues),
        "PASS" if not cf_issues else "FAIL",
        "; ".join(cf_issues),
        "Fix garbled copy strings or broken FB/IG media references across the 3-folder package."
        if cf_issues
        else "",
    )

    # Promoted filename hygiene gate (blocks leaked R&D prefixes like V2_02/E01/PathA or wrong MW_XXX codes)
    fn_issues = check_promoted_filename_hygiene(pkg_dir)
    report.add(
        "promoted_filename_hygiene",
        "firewall_sop",
        "Promoted .3mf / .stl filename hygiene",
        "Zero leaked R&D lab codes (V2_02, E01, PathA, Cycle/Wave), no wrong MW_XXX code, no dead umbrella folder",
        "Clean" if not fn_issues else "; ".join(fn_issues),
        "PASS" if not fn_issues else "FAIL",
        "; ".join(fn_issues),
        "Rename promoted .3mf/.stl files to start with the folder's MW_XXX[A-Z] ID (strip V2_XX/E0X/PathA) and archive any stale un-lettered umbrella folder."
        if fn_issues
        else "",
    )

    report.elapsed_sec = time.perf_counter() - t0
    return report


def audit_cults3d_v2(pkg_dir: Path) -> AuditReportV2:
    """
    Run Cooper-Proof Reality Audit v2 on a VelvetCaliper (Nora) Cults3D package.
    Enforces: 1600x1600 square galleries, zero EXIF, zero em/en dashes, strict
    CosplayDad/MakerWorld/GrimDad firewall (filenames, copy, zip members, and
    80-byte binary STL headers!), and zip STL count + price match.
    100% READ-ONLY.
    """
    t0 = time.perf_counter()
    pkg_dir = Path(pkg_dir)
    report = AuditReportV2(
        package_path=str(pkg_dir),
        package_name=pkg_dir.name,
        platform="Cults3D (VelvetCaliper)",
    )

    # 1. Square 1600x1600 gallery & zero EXIF
    imgs = sorted(
        p for p in pkg_dir.rglob("*") if p.is_file() and p.suffix.lower() in (".jpg", ".jpeg", ".png")
    )
    bad_sq: List[str] = []
    exif_leaks: List[str] = []
    for p in imgs:
        with Image.open(p) as im:
            if im.size != (1600, 1600):
                bad_sq.append(f"{p.name} ({im.size[0]}x{im.size[1]})")
            if im.getexif():
                exif_leaks.append(p.name)
    report.add(
        "cults3d_square_gallery",
        "optical",
        "Cults3D 1600x1600 gallery & zero EXIF",
        "All images 1600x1600, zero EXIF",
        f"{len(imgs)} images; bad_size={bad_sq}; exif_leaks={exif_leaks}",
        "PASS" if (imgs and not bad_sq and not exif_leaks) else "FAIL",
        "; ".join(([f"non-1600x1600: {bad_sq}"] if bad_sq else []) + ([f"EXIF present: {exif_leaks}"] if exif_leaks else [])),
        "Resize Cults3D gallery images to exact 1600x1600 and strip all EXIF metadata."
        if (bad_sq or exif_leaks or not imgs)
        else "",
    )

    # 2. Nora zero em/en dashes + VelvetCaliper firewall scan
    text_files = sorted(
        p for p in pkg_dir.rglob("*") if p.is_file() and p.suffix.lower() in (".txt", ".md", ".docx")
    )
    dash_hits: List[str] = []
    fw_hits: List[str] = []
    all_txts: List[str] = []
    for tf in text_files:
        txt = read_docx_full(tf)["text"] if tf.suffix.lower() == ".docx" else tf.read_text("utf-8", "replace")
        all_txts.append(txt)
        if "\u2014" in txt or "\u2013" in txt:
            dash_hits.append(tf.name)
        low_t = txt.lower()
        for fw in NORA_FIREWALL_EXTENDED:
            if fw in low_t:
                fw_hits.append(f"{tf.name}:{fw}")

    for p in pkg_dir.rglob("*"):
        plow = p.name.lower()
        for fw in NORA_FIREWALL_EXTENDED:
            if fw in plow:
                fw_hits.append(f"file:{p.name}:{fw}")

    report.add(
        "nora_zero_em_en_dashes",
        "firewall_sop",
        "Nora zero em/en dashes",
        "Zero '—' or '–' in VelvetCaliper copy",
        "0 em/en dashes" if not dash_hits else f"Found in: {dash_hits}",
        "PASS" if not dash_hits else "FAIL",
        f"Em/en dashes found in {dash_hits}" if dash_hits else "",
        "Replace all em/en dashes with plain hyphens, commas, or periods in Nora copy." if dash_hits else "",
    )

    # 3. Zip contents, STL 80-byte zeroed headers, firewall & count/price check
    zips = sorted(pkg_dir.glob("*.zip"))
    header_leaks: List[str] = []
    stl_count = 0
    zip_name = "NONE"
    if zips:
        zp = zips[0]
        zip_name = zp.name
        with zipfile.ZipFile(zp, "r") as z:
            for member in z.namelist():
                mlow = member.lower()
                for fw in NORA_FIREWALL_EXTENDED:
                    if fw in mlow:
                        fw_hits.append(f"zip:{member}:{fw}")
                if mlow.endswith(".stl"):
                    stl_count += 1
                    # Read ONLY the first 80 bytes via streaming open() (~100x faster on 100MB statue STLs!)
                    with z.open(member) as fp:
                        hdr = fp.read(80)
                    if any(b != 0 for b in hdr):
                        header_leaks.append(member)

    report.add(
        "brand_firewall_velvetcaliper",
        "firewall_sop",
        "VelvetCaliper / CosplayDad firewall",
        "Zero CosplayDad/MakerWorld/GrimDad/MW_/Kevin leaks",
        "0 firewall leaks" if not fw_hits else f"LEAKS: {fw_hits[:10]}",
        "PASS" if not fw_hits else "FAIL",
        "; ".join(fw_hits[:10]),
        "Remove all CosplayDad3D/MakerWorld/GrimDad/MW_ strings from copy, filenames, and zip entries."
        if fw_hits
        else "",
    )

    joined = "\n".join(all_txts)
    claimed_counts = sorted(
        {int(x) for x in re.findall(r"(\d+)\s*(?:watertight\s*)?(?:stls?|parts?|files?)", joined, re.I)}
    )
    count_ok = (not claimed_counts) or (stl_count in claimed_counts)
    has_price = bool(re.search(r"\$\s*\d+(?:\.\d{2})?", joined))
    zip_ok = bool(zips) and (stl_count > 0) and (not header_leaks) and count_ok and has_price
    zip_issues: List[str] = []
    if not zips:
        zip_issues.append("No .zip archive found")
    if stl_count == 0:
        zip_issues.append("0 STLs inside zip")
    if header_leaks:
        zip_issues.append(f"Non-zero 80-byte STL headers (metadata leak risk): {header_leaks}")
    if not count_ok:
        zip_issues.append(f"Copy claims {claimed_counts} STL(s) vs {stl_count} actual in zip")
    if not has_price:
        zip_issues.append("Price ($X.XX) missing from Cults3D copy")

    report.add(
        "cults3d_zip_and_headers",
        "firewall_sop",
        "Zip STL count, zeroed headers & price",
        f"claimed_counts={claimed_counts}, price={has_price}",
        f"{zip_name}: {stl_count} STLs, header_leaks={len(header_leaks)}",
        "PASS" if zip_ok else "FAIL",
        "; ".join(zip_issues),
        "Zero all 80-byte binary STL headers and sync zip STL count & price with Cults3D copy."
        if zip_issues
        else "",
    )

    # Promoted filename hygiene gate (blocks leaked R&D prefixes like V2_02/E01/PathA or wrong MW_XXX codes)
    fn_issues = check_promoted_filename_hygiene(pkg_dir)
    report.add(
        "promoted_filename_hygiene",
        "firewall_sop",
        "Promoted .3mf / .stl filename hygiene",
        "Zero leaked R&D lab codes (V2_02, E01, PathA, Cycle/Wave), no wrong MW_XXX code, no dead umbrella folder",
        "Clean" if not fn_issues else "; ".join(fn_issues),
        "PASS" if not fn_issues else "FAIL",
        "; ".join(fn_issues),
        "Rename promoted .3mf/.stl files to start with the folder's MW_XXX[A-Z] ID (strip V2_XX/E0X/PathA) and archive any stale un-lettered umbrella folder."
        if fn_issues
        else "",
    )

    report.elapsed_sec = time.perf_counter() - t0
    return report


def main(argv: Optional[Sequence[str]] = None) -> int:
    """Drop-in CLI entrypoint for Reality Audit v2 (100% read-only)."""
    import argparse

    ap = argparse.ArgumentParser(prog="audit_rules_v2", description="Cooper-Proof Reality Audit v2 (Read-Only)")
    ap.add_argument("target", help="Package directory path or MW_ code")
    ap.add_argument("--platform", choices=["auto", "makerworld", "cults3d"], default="auto")
    ap.add_argument("--json", action="store_true", help="Emit structured JSON report")
    args = ap.parse_args(argv)

    p = Path(args.target)
    if not p.exists():
        dr = find_drive_root()
        mw_dir = dr / "04_MakerWorld_Models"
        cand = next(
            (d for d in sorted(mw_dir.iterdir()) if d.is_dir() and (d.name.lower() == args.target.lower() or d.name.lower().startswith(args.target.lower() + "_"))),
            None,
        )
        if cand is None:
            raise FileNotFoundError(f"Package not found: {args.target!r}")
        p = cand

    plat = args.platform
    if plat == "auto":
        if (p / "MakerWorld_Ready").is_dir():
            plat = "makerworld"
        elif (p / "Cults3D_Ready").is_dir() or list(p.glob("*.zip")) or "velvetcaliper" in str(p).lower():
            plat = "cults3d"
        else:
            plat = "makerworld"

    if plat == "cults3d":
        target_dir = p / "Cults3D_Ready" if (p / "Cults3D_Ready").is_dir() else p
        rep = audit_cults3d_v2(target_dir)
    else:
        rep = audit_package_v2(p)

    if args.json:
        print(json.dumps(rep.to_dict(), indent=2))
    else:
        print(rep.to_markdown())
    return 0 if rep.verdict == "READY" else 1


if __name__ == "__main__":
    raise SystemExit(main())
