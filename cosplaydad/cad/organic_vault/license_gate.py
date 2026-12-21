"""
Strict Commercial-Safe License Gate & Provenance Tracking (`license_gate.py`)
=============================================================================
Enforces two non-negotiable @CosplayDad3D studio rules at the code level:
  1. ONLY verified CC0 / Public Domain / User-Original donors may enter the vault.
     Academic Non-Commercial (CC BY-NC) repos and user-uploaded 3D printing sites
     are hard-blocked so commercial MakerWorld / Cults3D work is never poisoned.
  2. Every donor and every mutated derivative writes a machine-readable
     `provenance.json` audit trail recording source, license, and exact transforms.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional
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

# Hard-blocked domains: NC/academic-only portals or maker-community upload sites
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
    """Raised when a donor mesh fails CC0 / Public Domain or domain safety checks."""


def normalize_license_tag(raw_license: str) -> str:
    return " ".join((raw_license or "").strip().lower().replace("_", " ").split())


def assert_commercial_safe_license(license_str: str, source_url: str = "") -> str:
    """
    Validate that a donor asset is strictly CC0 / Public Domain / User-Original
    and does NOT originate from a blocked NC or maker-community domain.
    """
    if source_url:
        host = (urlparse(source_url).hostname or "").lower()
        for blocked in BLOCKED_DOMAINS:
            if host == blocked or host.endswith("." + blocked):
                raise LicenseViolationError(
                    f"Blocked donor domain '{host}' ({blocked} is disallowed to prevent NC or maker-remix conflicts)."
                )

    norm = normalize_license_tag(license_str)
    if not norm:
        raise LicenseViolationError("Missing license metadata — refusing unverified donor mesh.")

    # Reject any Non-Commercial or No-Derivatives license explicitly
    if any(tok in norm for tok in ("nc", "non-commercial", "noncommercial", "nd", "no-deriv", "standard digital")):
        raise LicenseViolationError(f"Disallowed restrictive license '{license_str}' (commercial/derivative use required).")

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
