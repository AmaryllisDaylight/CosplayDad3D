"""
Promoted Filename Hygiene & R&D Lab Prefix Sanitizer (`cosplaydad.publishing.filename_hygiene`)
===============================================================================================
Single Source of Truth guardrail preventing internal R&D lab prefixes (`V2_02`, `E01`,
`K15`, `F01`, `IB02`, `PathA`, `Cycle7`, `Wave2`), mismatched `MW_XXX` codes, or stale
un-lettered parent umbrella folders (`MW_508_*` next to `MW_508A_*`) from leaking into
promoted `04_MakerWorld_Models/MW_XXX[A-Z]?_*` deliverables.

Zero external dependencies (stdlib only) so every audit, promotion, and packaging module
(`reality_audit`, `audit_rules_v2`, `terrain_promote`, `ferrari_packager`) can import it
cleanly with zero circular-import risk.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import List

# Leaked internal R&D lab filename tokens that must NEVER appear in promoted MW_XXX deliverables
LEAKED_LAB_FILENAME_RE = re.compile(
    r"(?:^|[_\-\s])("
    r"path[_-]?[ab]|"
    r"v2[_-]\d{2}|"
    r"e0[1-9]|e1[0-2]|"
    r"k0[1-9]|k1[0-5]|"
    r"f0[1-9]|f1[0-5]|"
    r"ib0[1-9]|ib1[0-5]|"
    r"cycle\d+|wave\d+"
    r")(?=[_\-\s.]|$)",
    re.IGNORECASE,
)

# Leading R&D lab prefix chains stripped automatically during promotion/packaging
_INTERNAL_LAB_PREFIX_RE = re.compile(
    r"^(?:(?:v\d+[_-]\d+|e\d{2}|f\d{2}|k\d{2}|t\d+|ib\d{2}|cycle\d+|wave\d+|path[_-]?[a-z]|r\d+|c\d+)[_-]+)+",
    re.IGNORECASE,
)

_FOLDER_MW_CODE_RE = re.compile(r"^(MW_\d{2,3}[A-Z]{0,2})(?:_|$)", re.IGNORECASE)
_FILE_MW_CODE_RE = re.compile(r"\b(MW_\d{2,3}[A-Z]{0,2})(?=[_\-.]|$)", re.IGNORECASE)
_COMBINED_MULTI_VARIANT_RE = re.compile(
    r"(?:^|[_\-\s])(combined|bundle|full[_-]?set|pair|duo)(?=[_\-\s.]|$)",
    re.IGNORECASE,
)


def strip_internal_lab_prefix(filename: str) -> str:
    """Strip internal R&D lab prefixes (e.g. `v2_02_path_a_`, `e01_path_a_`, `k15_r3_`) before MW_XXX promotion."""
    p = Path(filename)
    stem = p.stem
    ext = p.suffix
    cleaned = _INTERNAL_LAB_PREFIX_RE.sub("", stem).lstrip("_- ")
    return f"{cleaned or stem}{ext}"


def sanitize_promoted_filename(filename: str, mw_id: str = "") -> str:
    """
    Strip leading R&D lab prefixes AND ensure promoted deliverables carry the target `MW_XXX[A-Z]`
    prefix when `mw_id` is supplied (avoiding double `MW_XXX_MW_XXX_`).
    """
    cleaned = strip_internal_lab_prefix(filename)
    target = str(mw_id or "").strip().upper()
    if not target:
        return cleaned
    if cleaned.upper().startswith(f"{target}_") or cleaned.upper().startswith(f"{target}."):
        return cleaned
    return f"{target}_{cleaned}"


def _is_audited_deliverable(path: Path, allowed_exts: tuple[str, ...], check_plate_audit_jpg: bool) -> bool:
    if not path.is_file():
        return False
    suf = path.suffix.lower()
    if suf in allowed_exts:
        return True
    if check_plate_audit_jpg and suf == ".jpg" and path.name.lower().endswith("_plateaudit_3d.jpg"):
        return True
    return False


def check_promoted_filename_hygiene(pkg_dir: Path) -> List[str]:
    """
    Fail-closed hygiene check preventing leaked R&D lab codes (`V2_02`, `E01`, `K15`, `F01`,
    `PathA`, `Cycle7`, `Wave2`) or mismatched `MW_XXX` IDs inside promoted
    `06_Bambu_3MF_Profile/` (incl. `Individual_Single_Piece_3MFs/`),
    `05_Final_STL_Under500k/`, and `MakerWorld_Ready/` deliverables, and flagging any
    stale un-lettered parent umbrella folder left next to lettered siblings (`MW_508` + `MW_508A`).
    """
    issues: List[str] = []
    pkg_dir = Path(pkg_dir)
    m_code = _FOLDER_MW_CODE_RE.match(pkg_dir.name)
    folder_code = m_code.group(1).upper() if m_code else ""
    base_unlettered_code = (
        folder_code[:-1] if (folder_code and re.match(r"^MW_\d{3}[A-Z]$", folder_code)) else ""
    )

    scan_targets = [
        ("06_Bambu_3MF_Profile", pkg_dir / "06_Bambu_3MF_Profile", (".3mf",), True),
        (
            "06_Bambu_3MF_Profile/Individual_Single_Piece_3MFs",
            pkg_dir / "06_Bambu_3MF_Profile" / "Individual_Single_Piece_3MFs",
            (".3mf",),
            True,
        ),
        ("05_Final_STL_Under500k", pkg_dir / "05_Final_STL_Under500k", (".stl",), False),
        ("MakerWorld_Ready", pkg_dir / "MakerWorld_Ready", (".3mf", ".stl"), True),
    ]

    for rel_label, dpath, exts, check_audit_jpg in scan_targets:
        if not dpath.is_dir():
            continue
        for f in sorted(dpath.iterdir()):
            if not _is_audited_deliverable(f, exts, check_audit_jpg):
                continue
            bad = LEAKED_LAB_FILENAME_RE.findall(f.name)
            if bad:
                tokens = ", ".join(sorted({b for b in bad}))
                issues.append(f"{rel_label}/{f.name} leaks internal lab token(s): {tokens}")
            if folder_code:
                file_codes = [c.upper() for c in _FILE_MW_CODE_RE.findall(f.name)]
                is_combined_plate = bool(_COMBINED_MULTI_VARIANT_RE.search(f.name))
                wrong_codes = [
                    c
                    for c in file_codes
                    if c != folder_code
                    and not (is_combined_plate and base_unlettered_code and c == base_unlettered_code)
                ]
                if wrong_codes:
                    issues.append(
                        f"{rel_label}/{f.name} references wrong model code {wrong_codes} inside {folder_code}"
                    )

    # Check if a lettered folder (e.g. MW_508A_*) sits next to a dead un-lettered umbrella (MW_508_*)
    if base_unlettered_code and pkg_dir.parent.is_dir():
        for sib in sorted(pkg_dir.parent.iterdir()):
            if (
                sib.is_dir()
                and sib != pkg_dir
                and re.match(rf"^{re.escape(base_unlettered_code)}(?:_|$)", sib.name, re.I)
            ):
                # Skip Windows STATUS_DELETE_PENDING ghost tombstones (already deleted, waiting for Explorer handle release)
                try:
                    next(sib.iterdir(), None)
                except PermissionError:
                    continue
                issues.append(
                    f"Stale un-lettered umbrella folder '{sib.name}' still exists next to promoted '{pkg_dir.name}'"
                )
    return issues


def sanitize_3mf_internal_metadata(
    src_3mf: Path,
    dst_3mf: Path,
    *,
    mw_id: str,
    title: str = "",
    lab_id: str = "",
) -> Path:
    """
    Copy a verified `.3mf` archive to `dst_3mf` while losslessly replacing internal R&D lab
    prefixes (e.g. `IB09_`, `IB09_c5_`, `K15_`) in Bambu Studio object names, plate names, and
    `<metadata name="Title">` with the clean promoted `mw_id` prefix (`MW_510E_...`).
    Binary geometry / `<vertices>` / `<triangles>` payloads are NEVER altered.
    """
    import zipfile
    from xml.sax.saxutils import escape as _xml_escape

    target = str(mw_id or "").strip().upper()
    lab = str(lab_id or "").strip().upper()
    safe_title = _xml_escape(str(title)) if title else ""
    src_3mf = Path(src_3mf)
    dst_3mf = Path(dst_3mf)
    dst_3mf.parent.mkdir(parents=True, exist_ok=True)

    # Match `IB09_c5_` or `IB09_` (or any generic lab token when lab_id is given)
    lab_pat = (
        re.compile(rf"\b{re.escape(lab)}(?:_c\d+|_r\d+)?_", re.IGNORECASE)
        if lab
        else re.compile(r"\b(?:IB\d{2}|F\d{2}|K\d{2}|E\d{2})(?:_c\d+|_r\d+)?_", re.IGNORECASE)
    )
    bare_lab_pat = re.compile(rf"\b{re.escape(lab)}\b", re.IGNORECASE) if lab else None

    def _clean_xml_text(raw: str, is_model_xml: bool) -> str:
        # For large 3D/3dmodel.model files, ONLY transform metadata & object tags outside <mesh>...</mesh>
        if is_model_xml:
            parts = re.split(r"(<mesh\b.*?</mesh>)", raw, flags=re.DOTALL)
            out_parts: List[str] = []
            for idx, chunk in enumerate(parts):
                if idx % 2 == 1:
                    out_parts.append(chunk)  # untouched mesh payload
                else:
                    c = lab_pat.sub(f"{target}_", chunk)
                    if bare_lab_pat is not None:
                        c = bare_lab_pat.sub(target, c)
                    if safe_title:
                        c = re.sub(
                            r'(<metadata\s+name="Title"[^>]*>)(.*?)(</metadata>)',
                            lambda m: f"{m.group(1)}{safe_title}{m.group(3)}",
                            c,
                            flags=re.DOTALL,
                        )
                    out_parts.append(c)
            return "".join(out_parts)
        c = lab_pat.sub(f"{target}_", raw)
        if bare_lab_pat is not None:
            c = bare_lab_pat.sub(target, c)
        return c

    with zipfile.ZipFile(src_3mf, "r") as zin, zipfile.ZipFile(dst_3mf, "w", zipfile.ZIP_DEFLATED) as zout:
        for info in zin.infolist():
            data = zin.read(info.filename)
            low = info.filename.lower()
            if low.endswith(".model") or low.endswith("model_settings.config") or (
                low.startswith("metadata/plate_") and low.endswith(".json")
            ):
                try:
                    txt = data.decode("utf-8")
                    txt = _clean_xml_text(txt, is_model_xml=low.endswith(".model"))
                    data = txt.encode("utf-8")
                except UnicodeDecodeError:
                    pass
            zout.writestr(info, data)
    return dst_3mf
