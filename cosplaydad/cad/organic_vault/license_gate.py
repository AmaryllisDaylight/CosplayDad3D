"""
Practical Provenance Tracking & Optional License Filtering (`license_gate.py`)
==============================================================================
Records where every starting mesh or reference donor came from (`provenance.json`)
with a plain-English usage note — WITHOUT hard-blocking you from importing local
starting meshes, CC-BY models, or museum/CT scans for modification or inspiration!

  - Default mode (`strict_cc0=False`): Accepts any local/downloaded starting mesh
    or free API source (`CC0`, `CC-BY`, `CC-BY-SA`, `USER_ORIGINAL`, `STARTING_MESH`,
    `REFERENCE`, etc.) and stamps a clear practical usage note in `provenance.json`.
  - Opt-in strict mode (`strict_cc0=True`): Enforces strict CC0 / Public Domain /
    User-Original allowlist when explicitly requested.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import urlparse

ALLOWED_LICENSES = frozenset(
    {
        "cc0",
        "cc0-1.0",
        "cc0 1.0",
        "cc0 1.0 universal",
        "public_domain",
        "public-domain",
        "public domain",
        "pd0",
        "pdm",
        "user original",
        "user_original",
    }
)

ATTRIBUTION_LICENSES = frozenset(
    {
        "by",
        "cc-by",
        "cc by",
        "cc-by-4.0",
        "cc by 4.0",
        "cc-by-3.0",
        "cc by 3.0",
        "by-sa",
        "cc-by-sa",
        "cc by sa",
        "cc-by-sa-4.0",
        "cc by-sa 4.0",
    }
)

# Reference list used ONLY when strict_cc0=True is explicitly requested
BLOCKED_DOMAINS = frozenset(
    {
        "morphosource.org",
        "openheritage3d.org",
        "thingiverse.com",
        "printables.com",
        "makerworld.com",
        "myminifactory.com",
        "scanthe.world",
        "cults3d.com",
        "cgtrader.com",
        "turbosquid.com",
        "thangs.com",
        "yeggi.com",
    }
)


class LicenseViolationError(ValueError):
    """Raised only when strict_cc0=True validation rejects a donor mesh."""


def normalize_license_tag(raw_license: str) -> str:
    return " ".join((raw_license or "").strip().lower().replace("_", " ").split())


def normalize_donor_license(
    license_str: str = "",
    source_url: str = "",
    strict_cc0: bool = False,
) -> Tuple[str, str]:
    """
    Normalize a donor license tag and return `(clean_tag, usage_note)`.

    By default (`strict_cc0=False`), ANY starting/reference mesh is accepted so you
    can pull mesh inspiration or starting geometry from anywhere — we simply tag
    provenance clearly so you know whether credit is helpful or if it must be
    modified before publishing.
    """
    if strict_cc0:
        clean = assert_commercial_safe_license(license_str, source_url=source_url, strict_cc0=True)
        return clean, "Verified CC0 / Public Domain / User-Original (no credit required)."

    norm = normalize_license_tag(license_str)
    if not norm:
        return (
            "STARTING_MESH",
            "Starting/inspiration mesh — modify meaningfully before publishing (never upload untouched copy).",
        )

    if norm.startswith("cc0") or norm in ("pd0", "pdm", "public domain", "public-domain"):
        tag = "CC0-1.0" if norm.startswith("cc0") else "PUBLIC_DOMAIN"
        return tag, "CC0 / Public Domain — free to modify and publish commercially without attribution."

    if norm in ("user original", "user-original", "own scan"):
        return "USER_ORIGINAL", "User-owned mesh (no restrictions)."

    if norm in ("reference", "inspiration", "starting mesh", "starting-mesh", "local", "custom"):
        return (
            norm.upper().replace(" ", "_").replace("-", "_"),
            "Starting/inspiration mesh — modify meaningfully before publishing (never upload untouched copy).",
        )

    if norm in ATTRIBUTION_LICENSES or (
        ("cc-by" in norm or "cc by" in norm or norm in ("by", "by-sa"))
        and "nc" not in norm
        and "nd" not in norm
    ):
        tag = norm.upper().replace(" ", "-")
        if tag in ("BY", "BY-SA"):
            tag = f"CC-{tag}"
        return tag, "CC-BY — free to modify & publish; include a 1-line creator credit on MakerWorld."

    tag = norm.upper().replace(" ", "_")
    return (
        tag,
        "External starting/reference mesh — modify meaningfully before publishing (never upload untouched copy).",
    )


def assert_commercial_safe_license(
    license_str: str,
    source_url: str = "",
    strict_cc0: bool = True,
) -> str:
    """
    Optional strict validator. When `strict_cc0=False`, delegates to permissive
    `normalize_donor_license`. When `strict_cc0=True`, enforces CC0/PD/User-Original.
    """
    if not strict_cc0:
        tag, _ = normalize_donor_license(license_str, source_url=source_url, strict_cc0=False)
        return tag

    if source_url:
        host = (urlparse(source_url).hostname or "").lower()
        for blocked in BLOCKED_DOMAINS:
            if host == blocked or host.endswith("." + blocked):
                raise LicenseViolationError(
                    f"Blocked donor domain '{host}' in strict CC0 mode."
                )

    norm = normalize_license_tag(license_str)
    if not norm:
        raise LicenseViolationError("Missing license metadata in strict CC0 mode.")

    if any(tok in norm for tok in ("nc", "non-commercial", "noncommercial", "nd", "no-deriv", "standard digital")):
        raise LicenseViolationError(f"Disallowed restrictive license '{license_str}' in strict CC0 mode.")

    if norm not in ALLOWED_LICENSES and not norm.startswith("cc0"):
        raise LicenseViolationError(
            f"License '{license_str}' is not on the strict CC0/Public-Domain allowlist ({sorted(ALLOWED_LICENSES)})."
        )

    return "CC0-1.0" if norm.startswith("cc0") else norm.upper().replace(" ", "_")


@dataclass
class DonorProvenance:
    donor_id: str
    source: str
    title: str
    license: str
    category: str
    source_url: str
    download_url: str = ""
    authors: str = ""
    raw_triangles: int = 0
    norm_dims_mm: List[float] = field(default_factory=list)
    stl_path: str = ""
    fetched_utc: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    extra: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    def save(self, path: Path) -> Path:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(self.to_dict(), indent=2), encoding="utf-8")
        return path

    @classmethod
    def load(cls, path: Path) -> "DonorProvenance":
        data = json.loads(path.read_text(encoding="utf-8"))
        return cls(**{k: v for k, v in data.items() if k in cls.__dataclass_fields__})


@dataclass
class DerivativeProvenance:
    output_name: str
    output_stl: str
    donors: List[Dict[str, Any]]
    transforms_applied: List[str]
    hardware_fused: List[str]
    novelty_audit: Dict[str, Any]
    watertight_qa: Dict[str, Any] = field(default_factory=dict)
    created_utc: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    notes: str = ""

    def save(self, path: Path) -> Path:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(asdict(self), indent=2), encoding="utf-8")
        return path
