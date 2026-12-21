"""
Multi-Source Organic 3D Donor Search, Fetch & Ingestion (`sources.py`)
======================================================================
Open organic & reference 3D mesh sourcing across museum, photogrammetry, CT-scan,
and free community libraries:
  1. `smithsonian`  — Smithsonian 3D Digitization (`codepawl/smithsonian-3d-glb`
                      metadata.jsonl + direct GLB downloads, 100% CC0-1.0)
  2. `polyhaven`    — Poly Haven 3D Models API (`api.polyhaven.com`, 100% CC0;
                      geometry-only `.gltf` + `.bin` download skipping 16k textures!)
  3. `sketchfab`    — Sketchfab Data API (`downloadable=true`, default ALL free
                      models including CC0 & CC-BY; `sketchfab_cc0` filters CC0-only)
  4. `morphosource` — MorphoSource public REST API (`/api/media`, real museum CT
                      scanned skulls, bones, shells & fossils in 3D Mesh format)
  5. `scantheworld` — Scan The World museum statues/busts/gargoyles (MyMiniFactory
                      API v2 `cat=112` when `MMF_API_KEY` is set, or direct browse URL)
  6. `local`        — Already-cached vault donors + ANY local `.stl`/`.glb`/`.obj`/`.ply`
                      you drop in via `register-local` from anywhere!

All fetched/imported donors are stored on Google Drive in:
    `<DRIVE_ROOT>/05_Organic_Donor_Vault/<category>/<source>_<id>/`
with normalized `150 mm` centered binary STL, `provenance.json`, and optional
GPU-locked 4-view matte-clay audit contact sheet.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import tempfile
import urllib.parse
import urllib.request
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import manifold3d as mf
import numpy as np
import trimesh

from cosplaydad.cad.organic_vault.license_gate import (
    DonorProvenance,
    LicenseViolationError,
    assert_commercial_safe_license,
    normalize_donor_license,
)
from cosplaydad.cad.organic_vault.taxonomy import (
    expand_query_token_groups,
    matches_expanded_query,
)
from cosplaydad.cad.parts.print_assembly import acquire_blender_gpu_lock
from cosplaydad.cad.parts.wearable_armor import export_binary_stl_from_manifold
from cosplaydad.config import find_blender_exe, find_drive_root
from cosplaydad.labs.autolab.mesh_io import audit_prop_stl

USER_AGENT = "CosplayDad3D-OrganicVault/1.0"
SMITHSONIAN_HF_BASE = "https://huggingface.co/datasets/codepawl/smithsonian-3d-glb/resolve/main"
POLYHAVEN_API_BASE = "https://api.polyhaven.com"
SKETCHFAB_API_BASE = "https://api.sketchfab.com/v3"
MORPHOSOURCE_API_BASE = "https://www.morphosource.org/api"
MMF_API_BASE = "https://www.myminifactory.com/api/v2"

VALID_CATEGORIES = (
    "skulls",
    "bones",
    "humans",
    "medical",
    "animals",
    "marine",
    "plants",
    "wood",
    "rocks",
    "fossils",
    "statues",
    "creatures",
    "nature",
    "misc",
)


@dataclass
class SearchResult:
    source: str
    item_id: str
    title: str
    license: str
    triangles: int = 0
    categories: List[str] = field(default_factory=list)
    tags: List[str] = field(default_factory=list)
    authors: str = ""
    source_url: str = ""
    download_url: str = ""
    extra: Dict[str, Any] = field(default_factory=dict)

    @property
    def qualified_id(self) -> str:
        return f"{self.source}:{self.item_id}"

    def to_dict(self) -> Dict[str, Any]:
        d = asdict(self)
        d["qualified_id"] = self.qualified_id
        return d


def find_vault_root(override: Optional[Path] = None) -> Path:
    """Return the Google Drive Organic Donor Vault root (or override for testing)."""
    if override is not None:
        root = Path(override)
    else:
        env_p = os.environ.get("COSPLAYDAD_ORGANIC_VAULT")
        root = Path(env_p) if env_p else (find_drive_root() / "05_Organic_Donor_Vault")
    root.mkdir(parents=True, exist_ok=True)
    return root


def _http_get_bytes(url: str, headers: Optional[Dict[str, str]] = None, timeout: int = 45) -> bytes:
    hdrs = {"User-Agent": USER_AGENT}
    if headers:
        hdrs.update(headers)
    req = urllib.request.Request(url, headers=hdrs)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def _http_get_json(url: str, headers: Optional[Dict[str, str]] = None, timeout: int = 30) -> Any:
    return json.loads(_http_get_bytes(url, headers=headers, timeout=timeout).decode("utf-8", errors="replace"))


def _slugify(text: str) -> str:
    s = re.sub(r"[^a-zA-Z0-9_-]+", "_", text.strip()).strip("_").lower()
    return s[:80] or "donor"


def _infer_category(title: str, tags: Sequence[str] = ()) -> str:
    blob = f"{title} {' '.join(tags)}".lower()
    if any(w in blob for w in ("skull", "cranium", "mandible", "canis", "deer", "lion", "bear", "raven", "wolf")):
        return "skulls"
    if any(w in blob for w in ("claw", "talon", "horn", "antler", "tooth", "fang", "bone", "skeleton", "vertebra")):
        return "bones"
    if any(w in blob for w in ("human", "face", "bust", "hand", "torso", "mpfb", "life mask", "portrait")):
        return "humans"
    if any(w in blob for w in ("medical", "heart", "brain", "organ", "ribcage", "pelvis", "3dpx")):
        return "medical"
    if any(w in blob for w in ("whale", "dolphin", "shark", "fish", "crab", "coral", "acropora", "cetacea", "carcharhinus", "ray", "shell", "turtle")):
        return "marine"
    if any(w in blob for w in ("anthurium", "calathea", "celandine", "succulent", "fern", "palm", "flower", "leaf", "plant", "botany", "moss", "mushroom")):
        return "plants"
    if any(w in blob for w in ("root", "stump", "bark", "trunk", "branch", "log", "driftwood", "wood", "tree")):
        return "wood"
    if any(w in blob for w in ("rock", "boulder", "cliff", "stone", "slate")):
        return "rocks"
    if any(w in blob for w in ("fossil", "ammonite", "trilobite", "allosaurus", "mammoth", "trex", "dinosaur")):
        return "fossils"
    if any(w in blob for w in ("statue", "sculpture", "relief", "gargoyle", "carved", "buddha")):
        return "statues"
    return "misc"


# ==============================================================================
# 1. SMITHSONIAN 3D CC0 PROVIDER (Cached metadata.jsonl + Direct GLB)
# ==============================================================================
def _load_smithsonian_index(vault_root: Path, refresh: bool = False) -> List[Dict[str, Any]]:
    cache = vault_root / "_cache" / "smithsonian_metadata.jsonl"
    if refresh or not cache.is_file() or cache.stat().st_size < 10_000:
        cache.parent.mkdir(parents=True, exist_ok=True)
        url = f"{SMITHSONIAN_HF_BASE}/metadata.jsonl"
        data = _http_get_bytes(url, timeout=90)
        cache.write_bytes(data)

    records: List[Dict[str, Any]] = []
    for line in cache.read_text(encoding="utf-8", errors="replace").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            obj = json.loads(line)
        except json.JSONDecodeError:
            continue
        # Enforce strict CC0 allowlist at index read time
        if not str(obj.get("license", "")).lower().startswith("cc0"):
            continue
        records.append(obj)
    return records


def search_smithsonian(query: str, vault_root: Path, limit: int = 15, refresh: bool = False) -> List[SearchResult]:
    token_groups = expand_query_token_groups(query)
    records = _load_smithsonian_index(vault_root, refresh=refresh)
    scored: List[Tuple[int, Dict[str, Any]]] = []
    for r in records:
        title = str(r.get("title", ""))
        authors = str(r.get("authors", ""))
        kind = str(r.get("kind", ""))
        rid = str(r.get("id", ""))
        hay = f"{title} {authors} {kind} {rid}".lower()
        ok, rel_score = matches_expanded_query(hay, token_groups)
        if not ok:
            continue
        title_ok, title_score = matches_expanded_query(title.lower(), token_groups)
        tri_bonus = 3 if int(r.get("triangles", 0) or 0) >= 80_000 else 0
        scored.append((rel_score + (title_score if title_ok else 0) + tri_bonus, r))

    scored.sort(key=lambda x: (-x[0], -int(x[1].get("triangles", 0) or 0)))
    out: List[SearchResult] = []
    for _, r in scored[:limit]:
        files = r.get("files") or {}
        rel_glb = files.get("web") or files.get("engine") or r.get("file_name", "")
        dl_url = f"{SMITHSONIAN_HF_BASE}/{rel_glb}" if rel_glb else ""
        out.append(
            SearchResult(
                source="smithsonian",
                item_id=str(r["id"]),
                title=str(r.get("title", r["id"])),
                license=str(r.get("license", "CC0-1.0")),
                triangles=int(r.get("triangles", 0) or 0),
                categories=[str(r.get("kind", "museum scan"))],
                authors=str(r.get("authors", "Smithsonian Institution")),
                source_url=f"https://huggingface.co/datasets/codepawl/smithsonian-3d-glb/blob/main/{rel_glb}",
                download_url=dl_url,
                extra={"rel_glb": rel_glb, "web_bytes": r.get("web_bytes", 0)},
            )
        )
    return out


# ==============================================================================
# 2. POLY HAVEN 3D CC0 PROVIDER (100% CC0 — Geometry-Only GLTF+BIN Download)
# ==============================================================================
def _load_polyhaven_index(vault_root: Path, refresh: bool = False) -> Dict[str, Any]:
    cache = vault_root / "_cache" / "polyhaven_models.json"
    if refresh or not cache.is_file() or cache.stat().st_size < 1_000:
        cache.parent.mkdir(parents=True, exist_ok=True)
        data = _http_get_bytes(f"{POLYHAVEN_API_BASE}/assets?t=models", timeout=30)
        cache.write_bytes(data)
    return json.loads(cache.read_text(encoding="utf-8", errors="replace"))


def search_polyhaven(query: str, vault_root: Path, limit: int = 15, refresh: bool = False) -> List[SearchResult]:
    token_groups = expand_query_token_groups(query)
    catalog = _load_polyhaven_index(vault_root, refresh=refresh)
    scored: List[Tuple[int, str, Dict[str, Any]]] = []
    for aid, meta in catalog.items():
        name = str(meta.get("name", aid))
        cats = [str(c) for c in meta.get("categories", [])]
        tags = [str(t) for t in meta.get("tags", [])]
        hay = f"{aid} {name} {' '.join(cats)} {' '.join(tags)}".lower()
        ok, rel_score = matches_expanded_query(hay, token_groups)
        if not ok:
            continue
        t_ok, t_score = matches_expanded_query(f"{aid} {name}".lower(), token_groups)
        scored.append((rel_score + (t_score if t_ok else 0), aid, meta))

    scored.sort(key=lambda x: (-x[0], x[1]))
    out: List[SearchResult] = []
    for _, aid, meta in scored[:limit]:
        out.append(
            SearchResult(
                source="polyhaven",
                item_id=aid,
                title=str(meta.get("name", aid)),
                license="CC0-1.0",
                triangles=0,
                categories=[str(c) for c in meta.get("categories", [])],
                tags=[str(t) for t in meta.get("tags", [])],
                authors=", ".join(meta.get("authors", {}).keys()) or "Poly Haven",
                source_url=f"https://polyhaven.com/a/{aid}",
                download_url=f"{POLYHAVEN_API_BASE}/files/{aid}",
            )
        )
    return out


def _download_polyhaven_geometry_only(asset_id: str, dest_dir: Path) -> Path:
    """
    Download ONLY the `.gltf` + `.bin` geometry buffers from Poly Haven (skipping
    all heavy texture `.jpg`/`.exr` files) so a 3D photogrammetry mesh downloads
    in ~1–3 seconds at 1–10 MB instead of 300+ MB!
    """
    fmeta = _http_get_json(f"{POLYHAVEN_API_BASE}/files/{asset_id}", timeout=30)
    gltf_map = fmeta.get("gltf") or {}
    if not gltf_map:
        raise RuntimeError(f"Poly Haven asset '{asset_id}' has no glTF geometry entry.")

    # Pick lowest resolution tier (1k) — geometry mesh is identical across texture resolutions!
    res_pref = ["1k", "2k", "4k", "8k", "16k"]
    res_key = next((r for r in res_pref if r in gltf_map), next(iter(gltf_map.keys())))
    entry = gltf_map[res_key].get("gltf") or {}
    gltf_url = entry.get("url")
    if not gltf_url:
        raise RuntimeError(f"Poly Haven glTF URL missing for '{asset_id}' ({res_key}).")

    dest_dir.mkdir(parents=True, exist_ok=True)
    gltf_path = dest_dir / f"{asset_id}.gltf"
    raw_gltf = json.loads(_http_get_bytes(gltf_url, timeout=45).decode("utf-8"))

    # Download ONLY geometry buffer `.bin` files from `include`
    includes = entry.get("include") or {}
    for rel_name, info in includes.items():
        if rel_name.lower().endswith(".bin"):
            bin_path = dest_dir / Path(rel_name).name
            bin_path.write_bytes(_http_get_bytes(info["url"], timeout=60))

    # Strip image/texture URI references so trimesh/Blender never warn on skipped textures
    raw_gltf.pop("images", None)
    raw_gltf.pop("textures", None)
    for mat in raw_gltf.get("materials", []):
        pbr = mat.get("pbrMetallicRoughness")
        if isinstance(pbr, dict):
            pbr.pop("baseColorTexture", None)
            pbr.pop("metallicRoughnessTexture", None)
        for k in ("normalTexture", "occlusionTexture", "emissiveTexture"):
            mat.pop(k, None)
    for buf in raw_gltf.get("buffers", []):
        if "uri" in buf:
            buf["uri"] = Path(buf["uri"]).name

    gltf_path.write_text(json.dumps(raw_gltf), encoding="utf-8")
    return gltf_path


# ==============================================================================
# 3. SKETCHFAB FREE DOWNLOADABLE PROVIDER (All Free / CC-BY / CC0)
# ==============================================================================
def search_sketchfab(
    query: str,
    limit: int = 10,
    license_filter: str = "all",
) -> List[SearchResult]:
    """
    Search Sketchfab's free downloadable 3D catalog (`downloadable=true`).
      - `license_filter="all"` (default): ALL free downloadable models (CC0, CC-BY, etc.)
      - `license_filter="by"`: CC-BY attribution models
      - `license_filter="cc0"`: Strict CC0 models only
    """
    q_params: Dict[str, Any] = {
        "type": "models",
        "q": query.strip(),
        "downloadable": "true",
        "count": min(24, max(1, limit)),
    }
    lf = (license_filter or "all").strip().lower()
    if lf in ("cc0", "by", "by-sa", "by-nc", "by-nc-sa"):
        q_params["license"] = lf

    params = urllib.parse.urlencode(q_params)
    data = _http_get_json(f"{SKETCHFAB_API_BASE}/search?{params}", timeout=25)
    out: List[SearchResult] = []
    src_name = "sketchfab_cc0" if lf == "cc0" else "sketchfab"
    for m in data.get("results", [])[:limit]:
        if not m.get("isDownloadable"):
            continue
        uid = str(m.get("uid", ""))
        lic_slug = (m.get("license") or {}).get("slug")
        lic_lbl = str(lic_slug).upper() if lic_slug else (lf.upper() if lf != "all" else "FREE_DOWNLOADABLE")
        raw_url = str(m.get("viewerUrl") or "")
        clean_url = f"https://sketchfab.com/models/{uid}" if (not raw_url or "/none-" in raw_url) else raw_url
        out.append(
            SearchResult(
                source=src_name,
                item_id=uid,
                title=str(m.get("name", uid)),
                license=lic_lbl,
                triangles=int(m.get("faceCount", 0) or 0),
                categories=[c.get("name", "") for c in m.get("categories", [])],
                tags=[t.get("name", "") for t in m.get("tags", [])],
                authors=str((m.get("user") or {}).get("displayName", "")),
                source_url=clean_url,
                download_url=f"{SKETCHFAB_API_BASE}/models/{uid}/download",
            )
        )
    return out


def search_sketchfab_cc0(query: str, limit: int = 10) -> List[SearchResult]:
    """Convenience wrapper searching strict CC0 Sketchfab models."""
    return search_sketchfab(query, limit=limit, license_filter="cc0")


def _download_sketchfab(uid: str, dest_dir: Path, strict_cc0: bool = False) -> Tuple[Path, Dict[str, Any]]:
    """
    Fetch any free downloadable Sketchfab model (`SKETCHFAB_API_TOKEN` required for
    direct API archive download; otherwise prints the clean model URL for manual download).
    """
    meta = _http_get_json(f"{SKETCHFAB_API_BASE}/models/{uid}", timeout=25)
    lic = meta.get("license") or {}
    slug = str(lic.get("slug", "") or "free_downloadable")
    if strict_cc0:
        assert_commercial_safe_license(slug, source_url=str(meta.get("viewerUrl", "")), strict_cc0=True)

    viewer = str(meta.get("viewerUrl") or f"https://sketchfab.com/models/{uid}")
    token = os.environ.get("SKETCHFAB_API_TOKEN", "").strip()
    if not token:
        raise RuntimeError(
            f"Sketchfab model '{meta.get('name')}' ({slug.upper()}) -> {viewer}\n"
            "Set SKETCHFAB_API_TOKEN for automatic CLI download, or download the GLB/OBJ "
            "from that page and run `cd3d vault register-local <file> --title \"...\"`."
        )

    dl_info = _http_get_json(
        f"{SKETCHFAB_API_BASE}/models/{uid}/download",
        headers={"Authorization": f"Token {token}"},
        timeout=30,
    )
    glb_entry = dl_info.get("glb") or dl_info.get("gltf") or dl_info.get("source")
    if not glb_entry or not glb_entry.get("url"):
        raise RuntimeError(f"Sketchfab download endpoint returned no GLB/GLTF archive for '{uid}'.")

    dest_dir.mkdir(parents=True, exist_ok=True)
    ext = ".glb" if "glb" in dl_info else ".zip"
    raw_path = dest_dir / f"sketchfab_{uid}{ext}"
    raw_path.write_bytes(_http_get_bytes(glb_entry["url"], timeout=120))
    if ext == ".zip":
        import zipfile

        extract_dir = dest_dir / "extracted"
        with zipfile.ZipFile(raw_path, "r") as zf:
            zf.extractall(extract_dir)
        raw_path.unlink(missing_ok=True)
        for cand_ext in ("*.glb", "*.gltf", "*.stl", "*.obj", "*.ply"):
            found = list(extract_dir.rglob(cand_ext))
            if found:
                return found[0], meta
        raise RuntimeError(f"No mesh found inside Sketchfab archive for '{uid}'.")
    return raw_path, meta


# ==============================================================================
# 3B. MORPHOSOURCE PUBLIC 3D CT-SCAN MESH API (Skulls, Bones, Shells, Fossils)
# ==============================================================================
def _ms_first(val: Any, default: str = "") -> str:
    if isinstance(val, list):
        return str(val[0]) if val else default
    return str(val) if val not in (None, "") else default


def search_morphosource(query: str, limit: int = 10) -> List[SearchResult]:
    """
    Search Duke University's MorphoSource REST API (`/api/media`) for real museum
    CT-scanned 3D meshes (`media_type=Mesh` -> `.ply`/`.stl`/`.obj`). Automatically
    tries scientific Latin fallback terms if plain English returns sparse hits.
    """
    queries_to_try = [query.strip()]
    groups = expand_query_token_groups(query)
    if groups:
        # Add first Latin/expanded synonym distinct from raw query
        raw_low = query.strip().lower()
        for g in groups:
            for syn in g:
                if syn != raw_low and len(syn) >= 4:
                    queries_to_try.append(syn)
                    break
            if len(queries_to_try) >= 2:
                break

    seen: set[str] = set()
    raw_items: List[Dict[str, Any]] = []
    for q in queries_to_try:
        params = urllib.parse.urlencode(
            [
                ("q", q),
                ("f[media_type][]", "Mesh"),
                ("per_page", str(min(25, max(8, limit * 2)))),
            ]
        )
        data = _http_get_json(f"{MORPHOSOURCE_API_BASE}/media?{params}", timeout=25)
        media = (data.get("response") or {}).get("media") or []
        for item in media:
            mid = _ms_first(item.get("id"))
            if mid and mid not in seen:
                seen.add(mid)
                raw_items.append(item)
        if len(raw_items) >= limit:
            break

    # Prioritize open-visibility meshes first
    raw_items.sort(key=lambda m: (0 if _ms_first(m.get("visibility")).lower() == "open" else 1))

    out: List[SearchResult] = []
    for item in raw_items[:limit]:
        mid = _ms_first(item.get("id"))
        part = _ms_first(item.get("part"))
        taxon = _ms_first(item.get("physical_object_taxonomy_name"))
        base_title = _ms_first(item.get("title"), f"MorphoSource Mesh {mid}")
        title = f"{taxon} — {part}" if (taxon and part and taxon.lower() not in base_title.lower()) else (
            f"{taxon}: {base_title}" if (taxon and taxon.lower() not in base_title.lower()) else base_title
        )
        raw_lic = _ms_first(item.get("license"), "MORPHOSOURCE")
        if "creativecommons.org/licenses/" in raw_lic:
            lic_lbl = "CC-" + raw_lic.split("/licenses/")[-1].strip("/").replace("/", "-").upper()
        elif "publicdomain/zero" in raw_lic:
            lic_lbl = "CC0-1.0"
        else:
            lic_lbl = _ms_first(item.get("visibility"), "MORPHOSOURCE").upper()
        holder = _ms_first(item.get("ip_holder")) or _ms_first(item.get("physical_object_organization"), "MorphoSource")
        mime = _ms_first(item.get("mime_type"))
        out.append(
            SearchResult(
                source="morphosource",
                item_id=mid,
                title=title,
                license=lic_lbl,
                triangles=0,
                categories=[_ms_first(item.get("physical_object_type"), "CT Mesh")],
                tags=[t for t in (taxon, part, mime) if t],
                authors=holder,
                source_url=f"https://www.morphosource.org/concern/media/{mid}",
                download_url=f"{MORPHOSOURCE_API_BASE}/download/{mid}",
                extra={"visibility": _ms_first(item.get("visibility")), "mime_type": mime},
            )
        )
    return out


def _download_morphosource(media_id: str, dest_dir: Path) -> Tuple[Path, Dict[str, Any]]:
    """
    Download a MorphoSource 3D mesh bundle using `MORPHOSOURCE_API_KEY` (from your
    free MorphoSource profile), or point directly to the media page for manual grab.
    """
    meta_resp = _http_get_json(f"{MORPHOSOURCE_API_BASE}/media/{media_id}", timeout=25)
    media = (meta_resp.get("response") or {}).get("media") or meta_resp
    if isinstance(media, list):
        media = media[0] if media else {}
    page_url = f"https://www.morphosource.org/concern/media/{media_id}"
    api_key = os.environ.get("MORPHOSOURCE_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError(
            f"MorphoSource 3D mesh '{_ms_first(media.get('title'), media_id)}' -> {page_url}\n"
            "Set MORPHOSOURCE_API_KEY for direct CLI download, or download the .ply/.stl/.zip "
            "from that page and run `cd3d vault register-local <file> --title \"...\"`."
        )

    dest_dir.mkdir(parents=True, exist_ok=True)
    raw_bytes = _http_get_bytes(
        f"{MORPHOSOURCE_API_BASE}/download/{media_id}",
        headers={"X-API-KEY": api_key, "Authorization": f"Bearer {api_key}"},
        timeout=120,
    )
    raw_zip = dest_dir / f"morphosource_{media_id}.zip"
    raw_zip.write_bytes(raw_bytes)
    import zipfile

    if zipfile.is_zipfile(raw_zip):
        extract_dir = dest_dir / "extracted"
        with zipfile.ZipFile(raw_zip, "r") as zf:
            zf.extractall(extract_dir)
        raw_zip.unlink(missing_ok=True)
        for cand_ext in ("*.stl", "*.ply", "*.obj", "*.glb", "*.gltf"):
            found = list(extract_dir.rglob(cand_ext))
            if found:
                return found[0], media
        raise RuntimeError(f"Downloaded MorphoSource bundle for '{media_id}' contained no 3D mesh file.")
    # Raw uncompressed PLY/STL
    ext = ".ply" if raw_bytes[:3] == b"ply" else ".stl"
    mesh_p = dest_dir / f"morphosource_{media_id}{ext}"
    raw_zip.rename(mesh_p)
    return mesh_p, media


# ==============================================================================
# 3C. SCAN THE WORLD (MyMiniFactory API v2 cat=112 Museum Statues & Busts)
# ==============================================================================
def search_scantheworld(query: str, limit: int = 10) -> List[SearchResult]:
    """
    Search Scan The World's 25,000+ museum statues, busts, and architectural carvings
    via MyMiniFactory API v2 (`cat=112`) when `MMF_API_KEY` is configured, or return
    a direct clickable browse link so you can grab and `register-local` any mesh.
    """
    api_key = os.environ.get("MMF_API_KEY", "").strip()
    browse_url = f"https://www.myminifactory.com/scantheworld/full-collection/?search={urllib.parse.quote_plus(query.strip())}"
    if not api_key:
        return [
            SearchResult(
                source="scantheworld",
                item_id="browse",
                title=f"Browse Scan The World for '{query}' (set MMF_API_KEY for live API results)",
                license="SCAN_THE_WORLD",
                source_url=browse_url,
                authors="MyMiniFactory / Scan The World",
            )
        ]

    params = urllib.parse.urlencode(
        {"q": query.strip(), "cat": "112", "rec_cat": "1", "per_page": min(24, max(1, limit)), "key": api_key}
    )
    data = _http_get_json(f"{MMF_API_BASE}/search?{params}", timeout=25)
    out: List[SearchResult] = []
    for item in (data.get("items") or [])[:limit]:
        oid = str(item.get("id", ""))
        out.append(
            SearchResult(
                source="scantheworld",
                item_id=oid,
                title=str(item.get("name", oid)),
                license="SCAN_THE_WORLD",
                authors=str((item.get("designer") or {}).get("name", "Scan The World")),
                source_url=str(item.get("url") or browse_url),
            )
        )
    return out


# ==============================================================================
# 4. LOCAL VAULT SEARCH & UNIFIED MULTI-SOURCE SEARCH
# ==============================================================================
def list_vault_donors(vault_root: Optional[Path] = None, category: Optional[str] = None) -> List[DonorProvenance]:
    root = find_vault_root(vault_root)
    out: List[DonorProvenance] = []
    for prov_file in sorted(root.rglob("provenance.json")):
        if "_cache" in prov_file.parts:
            continue
        try:
            prov = DonorProvenance.load(prov_file)
            if category and prov.category.lower() != category.lower():
                continue
            out.append(prov)
        except Exception:
            continue
    return out


def search_local_vault(query: str, vault_root: Path, limit: int = 15) -> List[SearchResult]:
    token_groups = expand_query_token_groups(query)
    out: List[SearchResult] = []
    for prov in list_vault_donors(vault_root):
        hay = f"{prov.donor_id} {prov.title} {prov.category} {prov.authors} {prov.source}".lower()
        ok, _ = matches_expanded_query(hay, token_groups)
        if ok:
            out.append(
                SearchResult(
                    source="local",
                    item_id=prov.donor_id,
                    title=prov.title,
                    license=prov.license,
                    triangles=prov.raw_triangles,
                    categories=[prov.category],
                    authors=prov.authors,
                    source_url=prov.source_url,
                    download_url=prov.stl_path,
                )
            )
    return out[:limit]


def search_donors(
    query: str,
    sources: Sequence[str] = ("smithsonian", "polyhaven", "sketchfab", "morphosource", "local"),
    limit: int = 15,
    vault_root: Optional[Path] = None,
    refresh_cache: bool = False,
    license_filter: str = "all",
) -> List[SearchResult]:
    """Search one or more organic 3D mesh & CT-scan sources."""
    root = find_vault_root(vault_root)
    results: List[SearchResult] = []
    per_src = max(5, limit)
    for src in sources:
        s = src.strip().lower()
        try:
            if s == "smithsonian":
                results.extend(search_smithsonian(query, root, limit=per_src, refresh=refresh_cache))
            elif s == "polyhaven":
                results.extend(search_polyhaven(query, root, limit=per_src, refresh=refresh_cache))
            elif s == "sketchfab":
                results.extend(search_sketchfab(query, limit=per_src, license_filter=license_filter))
            elif s == "sketchfab_cc0":
                results.extend(search_sketchfab(query, limit=per_src, license_filter="cc0"))
            elif s == "morphosource":
                results.extend(search_morphosource(query, limit=per_src))
            elif s in ("scantheworld", "stw"):
                results.extend(search_scantheworld(query, limit=per_src))
            elif s == "local":
                results.extend(search_local_vault(query, root, limit=per_src))
        except Exception as exc:
            # Never crash unified search if one external endpoint is transiently down
            results.append(
                SearchResult(
                    source=s,
                    item_id="_error",
                    title=f"[Source unavailable: {exc}]",
                    license="N/A",
                )
            )
    return results


# ==============================================================================
# 5. MESH INGESTION -> NORMALIZED 150mm WATERTIGHT STL + OPTIONAL 4-VIEW CLAY
# ==============================================================================
def _load_mesh_via_trimesh(raw_mesh_path: Path) -> trimesh.Trimesh:
    loaded = trimesh.load(str(raw_mesh_path), force="scene")
    if isinstance(loaded, trimesh.Scene):
        meshes = [g for g in loaded.dump() if isinstance(g, trimesh.Trimesh) and len(g.faces) > 0]
        if not meshes:
            raise ValueError(f"No triangle geometry in scene: {raw_mesh_path}")
        mesh = trimesh.util.concatenate(meshes)
    elif isinstance(loaded, trimesh.Trimesh):
        mesh = loaded
    else:
        raise ValueError(f"Unsupported loaded type {type(loaded)} for {raw_mesh_path}")
    mesh.merge_vertices()
    mesh.remove_unreferenced_vertices()
    return mesh


def _blender_convert_to_stl(raw_mesh_path: Path, stl_out: Path, target_span_mm: float = 150.0) -> None:
    """Fallback converter via headless Blender 5.2 (handles Draco GLBs & complex glTF scenes)."""
    script = r'''
import sys, json, bpy, mathutils
cfg = json.loads(sys.argv[sys.argv.index("--") + 1])
bpy.ops.wm.read_factory_settings(use_empty=True)
p = cfg["in_path"]
if p.lower().endswith((".glb", ".gltf")):
    bpy.ops.import_scene.gltf(filepath=p)
elif p.lower().endswith(".stl"):
    bpy.ops.wm.stl_import(filepath=p)
elif p.lower().endswith(".obj"):
    bpy.ops.wm.obj_import(filepath=p)
elif p.lower().endswith(".ply"):
    bpy.ops.wm.ply_import(filepath=p)
meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
if not meshes:
    raise RuntimeError("No mesh objects imported")
for o in bpy.context.scene.objects: o.select_set(False)
for o in meshes: o.select_set(True)
bpy.context.view_layer.objects.active = meshes[0]
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
if len(meshes) > 1:
    bpy.ops.object.join()
obj = bpy.context.view_layer.objects.active
pts = [obj.matrix_world @ mathutils.Vector(c) for c in obj.bound_box]
xs, ys, zs = [v.x for v in pts], [v.y for v in pts], [v.z for v in pts]
cx, cy, cz = 0.5*(min(xs)+max(xs)), 0.5*(min(ys)+max(ys)), 0.5*(min(zs)+max(zs))
span = max(1e-5, max(xs)-min(xs), max(ys)-min(ys), max(zs)-min(zs))
s = float(cfg["target_span_mm"]) / span
obj.location = (-cx, -cy, -cz)
bpy.ops.object.transform_apply(location=True, rotation=False, scale=False)
obj.scale = (s, s, s)
bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
bpy.ops.wm.stl_export(filepath=cfg["out_stl"], export_selected_objects=True, ascii_format=False)
'''
    with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False, encoding="utf-8") as tf:
        tf.write(script)
        sp = Path(tf.name)
    try:
        res = subprocess.run(
            [
                find_blender_exe(),
                "--background",
                "--factory-startup",
                "--python-exit-code",
                "1",
                "--python",
                str(sp),
                "--",
                json.dumps({"in_path": str(raw_mesh_path), "out_stl": str(stl_out), "target_span_mm": target_span_mm}),
            ],
            capture_output=True,
            text=True,
            timeout=180,
        )
        if res.returncode != 0:
            raise RuntimeError(f"Blender mesh import failed:\n{res.stderr[-1200:]}")
    finally:
        sp.unlink(missing_ok=True)


def ingest_mesh_to_normalized_stl(
    raw_mesh_path: Path,
    stl_out: Path,
    target_span_mm: float = 150.0,
    max_tris: int = 180_000,
) -> Dict[str, Any]:
    """
    Convert any raw GLB/GLTF/OBJ/STL donor into a centered, `target_span_mm`-normalized
    binary STL (trying fast pure-Python `trimesh` first, falling back to headless
    Blender for Draco-compressed GLBs), and run `audit_prop_stl` telemetry.
    """
    stl_out.parent.mkdir(parents=True, exist_ok=True)
    mesh: Optional[trimesh.Trimesh] = None
    try:
        mesh = _load_mesh_via_trimesh(raw_mesh_path)
    except Exception:
        _blender_convert_to_stl(raw_mesh_path, stl_out, target_span_mm=target_span_mm)
        mesh = _load_mesh_via_trimesh(stl_out)

    bounds = mesh.bounds
    center = 0.5 * (bounds[0] + bounds[1])
    extents = bounds[1] - bounds[0]
    span = float(max(extents[0], extents[1], extents[2], 1e-6))
    scale = float(target_span_mm) / span

    verts = (np.asarray(mesh.vertices, dtype=np.float64) - center) * scale
    faces = np.asarray(mesh.faces, dtype=np.uint32)

    # Try clean manifold export if closed, otherwise write normalized binary STL directly
    norm_mesh = trimesh.Trimesh(vertices=verts, faces=faces, process=False)
    try:
        m = mf.Manifold(
            mf.Mesh(
                vert_properties=verts.astype(np.float32),
                tri_verts=faces.astype(np.uint32),
            )
        )
        if m.status() == mf.Error.NoError and m.num_tri() > 0:
            export_binary_stl_from_manifold(m, stl_out, keep_largest_island=False, max_tris=max_tris)
        else:
            norm_mesh.export(str(stl_out))
    except Exception:
        norm_mesh.export(str(stl_out))

    qa = audit_prop_stl(stl_out)
    dims = [round(float(x), 1) for x in (extents * scale)]
    return {"tris": int(qa.get("triangles", len(faces))), "norm_dims_mm": dims, "qa": qa}


def render_donor_contact_sheet(stl_path: Path, out_jpg: Path, title: str) -> Path:
    """Render a quick GPU-locked 4-view matte-clay contact sheet for donor inspection."""
    script = r'''
import json, math, sys, bpy, mathutils
cfg = json.loads(sys.argv[sys.argv.index("--") + 1])
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "CYCLES"; sc.cycles.samples = 24; sc.cycles.use_denoising = True
try:
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for dt in ("OPTIX", "CUDA"):
        try:
            prefs.compute_device_type = dt; prefs.get_devices()
            if any(d.type == dt for d in prefs.devices):
                for d in prefs.devices: d.use = (d.type == dt)
                sc.cycles.device = "GPU"; break
        except Exception: pass
except Exception: sc.cycles.device = "CPU"
bpy.ops.wm.stl_import(filepath=cfg["stl"])
obj = [o for o in sc.objects if o.type == "MESH"][0]
for p in obj.data.polygons: p.use_smooth = True
pts = [obj.matrix_world @ mathutils.Vector(c) for c in obj.bound_box]
xs, ys, zs = [v.x for v in pts], [v.y for v in pts], [v.z for v in pts]
tp = mathutils.Vector((0.5*(min(xs)+max(xs)), 0.5*(min(ys)+max(ys)), 0.5*(min(zs)+max(zs))))
span = max(1e-3, max(xs)-min(xs), max(ys)-min(ys), max(zs)-min(zs))
m = bpy.data.materials.new("VaultClay"); m.use_nodes = True
nt = m.node_tree; bsdf = nt.nodes.get("Principled BSDF")
ao = nt.nodes.new("ShaderNodeAmbientOcclusion"); ao.samples = 8; ao.inputs["Distance"].default_value = span * 0.10
mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"
mix.inputs["A"].default_value = (0.12, 0.13, 0.15, 1.0)
mix.inputs["B"].default_value = (0.52, 0.53, 0.56, 1.0)
nt.links.new(ao.outputs["AO"], mix.inputs["Factor"])
nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
bsdf.inputs["Metallic"].default_value = 0.0; bsdf.inputs["Roughness"].default_value = 0.56
obj.data.materials.clear(); obj.data.materials.append(m)
w = bpy.data.worlds.new("W"); sc.world = w; w.use_nodes = True
bg = w.node_tree.nodes.get("Background"); bg.inputs["Color"].default_value = (0.14, 0.16, 0.20, 1.0); bg.inputs["Strength"].default_value = 0.45
d = span * 2.2; be = d*d*4.5
def area(n, loc, e, sx, sy, col):
    ld = bpy.data.lights.new(n, "AREA"); ld.shape = "RECTANGLE"; ld.energy = e; ld.size = sx; ld.size_y = sy; ld.color = col
    lo = bpy.data.objects.new(n, ld); sc.collection.objects.link(lo); lo.location = loc
    lo.rotation_euler = (tp - mathutils.Vector(loc)).to_track_quat("-Z", "Y").to_euler()
area("Key", (tp.x - d*0.9, tp.y - d*0.85, tp.z + d*0.45), be*2.2, span*0.55, span*1.2, (1.0, 0.97, 0.92))
area("Fill", (tp.x + d*1.0, tp.y - d*0.6, tp.z - d*0.2), be*0.5, span*0.85, span*1.2, (0.85, 0.92, 1.0))
area("Rim", (tp.x + d*0.6, tp.y + d*1.1, tp.z + d*0.4), be*1.7, span*0.6, span*1.2, (1.0, 0.93, 0.84))
cd = bpy.data.cameras.new("C"); cd.lens = 85.0; cd.sensor_width = 36.0; cd.sensor_height = 24.0; cd.sensor_fit = "VERTICAL"
cd.clip_start = 0.5; cd.clip_end = max(5000.0, span * 40.0)
co = bpy.data.objects.new("C", cd); sc.collection.objects.link(co); sc.camera = co
sc.render.image_settings.file_format = "PNG"; sc.render.resolution_x = 440; sc.render.resolution_y = 330
dist = (0.5 * span * 1.28) / ((cd.sensor_height*0.5)/cd.lens) + span * 0.45
for vi, (az, el) in enumerate([(0, 4), (90, 4), (0, 82), (-38, 22)]):
    ar, er = math.radians(az), math.radians(el)
    co.location = (tp.x + dist*math.cos(er)*math.sin(ar), tp.y - dist*math.cos(er)*math.cos(ar), tp.z + dist*math.sin(er))
    co.rotation_euler = (tp - co.location).to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = cfg["prefix"] + f"_v{vi}.png"
    bpy.ops.render.render(write_still=True)
'''
    from PIL import Image, ImageDraw

    prefix = str(out_jpg.parent / f"_tmp_{out_jpg.stem}")
    with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False, encoding="utf-8") as tf:
        tf.write(script)
        sp = Path(tf.name)
    try:
        with acquire_blender_gpu_lock():
            res = subprocess.run(
                [
                    find_blender_exe(),
                    "--background",
                    "--factory-startup",
                    "--python-exit-code",
                    "1",
                    "--python",
                    str(sp),
                    "--",
                    json.dumps({"stl": str(stl_path), "prefix": prefix}),
                ],
                capture_output=True,
                text=True,
                timeout=180,
            )
            if res.returncode != 0:
                raise RuntimeError(f"Blender clay render failed:\n{res.stderr[-1200:]}")
    finally:
        sp.unlink(missing_ok=True)

    tw, th = 440, 330
    board = Image.new("RGB", (tw * 4 + 20, th + 48), (15, 18, 24))
    draw = ImageDraw.Draw(board)
    draw.text((14, 14), title, fill=(242, 220, 152))
    labels = ["FRONT (-Y)", "SIDE (+X)", "TOP (+Z)", "3/4 HERO"]
    for vi, lbl in enumerate(labels):
        p = Path(f"{prefix}_v{vi}.png")
        if p.is_file():
            im = Image.open(p).convert("RGB").resize((tw, th), Image.Resampling.LANCZOS)
            board.paste(im, (10 + vi * tw, 40))
            draw.text((18 + vi * tw, 40 + th - 20), lbl, fill=(230, 236, 246))
            p.unlink(missing_ok=True)
    out_jpg.parent.mkdir(parents=True, exist_ok=True)
    board.save(out_jpg, quality=92)
    return out_jpg


# ==============================================================================
# 6. UNIFIED FETCH & LOCAL REGISTRATION
# ==============================================================================
def fetch_donor(
    qualified_id: str,
    category: Optional[str] = None,
    vault_root: Optional[Path] = None,
    target_span_mm: float = 150.0,
    render_preview: bool = False,
) -> DonorProvenance:
    """
    Fetch a verified CC0 donor by `<source>:<item_id>` (e.g. `polyhaven:dead_tree_trunk`
    or `smithsonian:canis-dirus-...`), ingest into normalized `150 mm` binary STL,
    and save strict `provenance.json` inside the Google Drive Organic Donor Vault.
    """
    if ":" not in qualified_id:
        raise ValueError("qualified_id must use '<source>:<item_id>' format (e.g., 'polyhaven:dead_tree_trunk').")
    source, item_id = qualified_id.split(":", 1)
    source = source.strip().lower()
    item_id = item_id.strip()
    root = find_vault_root(vault_root)

    if source == "smithsonian":
        matches = [r for r in _load_smithsonian_index(root) if str(r.get("id")) == item_id]
        if not matches:
            raise KeyError(f"Smithsonian CC0 item '{item_id}' not found in metadata.jsonl.")
        rec = matches[0]
        lic = assert_commercial_safe_license(str(rec.get("license", "")), source_url=SMITHSONIAN_HF_BASE)
        files = rec.get("files") or {}
        rel_glb = files.get("web") or files.get("engine") or rec.get("file_name", "")
        dl_url = f"{SMITHSONIAN_HF_BASE}/{rel_glb}"
        title = str(rec.get("title", item_id))
        cat = category or _infer_category(title, [str(rec.get("kind", ""))])
        item_dir = root / cat / f"smithsonian_{_slugify(item_id)}"
        item_dir.mkdir(parents=True, exist_ok=True)
        raw_path = item_dir / f"{_slugify(item_id)}.glb"
        if not raw_path.is_file() or raw_path.stat().st_size < 10_000:
            raw_path.write_bytes(_http_get_bytes(dl_url, timeout=90))
        authors = str(rec.get("authors", "Smithsonian Institution"))
        src_url = f"https://huggingface.co/datasets/codepawl/smithsonian-3d-glb/blob/main/{rel_glb}"

    elif source == "polyhaven":
        catalog = _load_polyhaven_index(root)
        if item_id not in catalog:
            raise KeyError(f"Poly Haven asset '{item_id}' not found in models catalog.")
        meta = catalog[item_id]
        lic = assert_commercial_safe_license("CC0-1.0", source_url=f"https://polyhaven.com/a/{item_id}")
        title = str(meta.get("name", item_id))
        cat = category or _infer_category(title, [*(meta.get("categories") or []), *(meta.get("tags") or [])])
        item_dir = root / cat / f"polyhaven_{_slugify(item_id)}"
        raw_dir = item_dir / "_raw_gltf"
        raw_path = _download_polyhaven_geometry_only(item_id, raw_dir)
        authors = ", ".join((meta.get("authors") or {}).keys()) or "Poly Haven"
        src_url = f"https://polyhaven.com/a/{item_id}"
        dl_url = f"{POLYHAVEN_API_BASE}/files/{item_id}"

    elif source in ("sketchfab", "sketchfab_cc0"):
        tmp_dir = root / "_tmp_sketchfab" / _slugify(item_id)
        raw_path, meta = _download_sketchfab(item_id, tmp_dir, strict_cc0=(source == "sketchfab_cc0"))
        lic, _ = normalize_donor_license(
            str((meta.get("license") or {}).get("slug", "") or "free_downloadable"),
            source_url=str(meta.get("viewerUrl", "")),
            strict_cc0=(source == "sketchfab_cc0"),
        )
        title = str(meta.get("name", item_id))
        cat = category or _infer_category(title, [t.get("name", "") for t in meta.get("tags", [])])
        item_dir = root / cat / f"sketchfab_{_slugify(item_id)}"
        item_dir.mkdir(parents=True, exist_ok=True)
        final_raw = item_dir / raw_path.name
        shutil.copy2(raw_path, final_raw)
        shutil.rmtree(tmp_dir, ignore_errors=True)
        raw_path = final_raw
        authors = str((meta.get("user") or {}).get("displayName", ""))
        src_url = str(meta.get("viewerUrl") or f"https://sketchfab.com/models/{item_id}")
        dl_url = f"{SKETCHFAB_API_BASE}/models/{item_id}/download"

    elif source == "morphosource":
        tmp_dir = root / "_tmp_morphosource" / _slugify(item_id)
        raw_path, meta = _download_morphosource(item_id, tmp_dir)
        lic, _ = normalize_donor_license(_ms_first(meta.get("license"), "MORPHOSOURCE"), strict_cc0=False)
        title = _ms_first(meta.get("title"), f"MorphoSource {item_id}")
        cat = category or _infer_category(title, [_ms_first(meta.get("part")), _ms_first(meta.get("physical_object_taxonomy_name"))])
        item_dir = root / cat / f"morphosource_{_slugify(item_id)}"
        item_dir.mkdir(parents=True, exist_ok=True)
        final_raw = item_dir / raw_path.name
        shutil.copy2(raw_path, final_raw)
        shutil.rmtree(tmp_dir, ignore_errors=True)
        raw_path = final_raw
        authors = _ms_first(meta.get("ip_holder"), "MorphoSource")
        src_url = f"https://www.morphosource.org/concern/media/{item_id}"
        dl_url = f"{MORPHOSOURCE_API_BASE}/download/{item_id}"
    else:
        raise ValueError(f"Unsupported donor source '{source}'.")

    stl_out = item_dir / f"{_slugify(item_id)}_norm{int(target_span_mm)}.stl"
    info = ingest_mesh_to_normalized_stl(raw_path, stl_out, target_span_mm=target_span_mm)

    if render_preview:
        render_donor_contact_sheet(stl_out, item_dir / "contact_sheet_clay.jpg", f"{source.upper()} CC0: {title}")

    prov = DonorProvenance(
        donor_id=f"{source}:{item_id}",
        source=source,
        title=title,
        license=lic,
        category=cat,
        source_url=src_url,
        download_url=dl_url,
        authors=authors,
        raw_triangles=info["tris"],
        norm_dims_mm=info["norm_dims_mm"],
        stl_path=str(stl_out),
        extra={"qa_summary": {k: info["qa"].get(k) for k in ("open_edges", "nonmanifold_edges", "islands", "is_closed_manifold")}},
    )
    prov.save(item_dir / "provenance.json")
    return prov


def register_local_scan(
    mesh_path: Path,
    title: str,
    category: str = "misc",
    license_str: str = "starting_mesh",
    source_url: str = "",
    authors: str = "",
    vault_root: Optional[Path] = None,
    target_span_mm: float = 150.0,
    render_preview: bool = False,
    strict_cc0: bool = False,
) -> DonorProvenance:
    """
    Register ANY local `.stl`/`.glb`/`.obj`/`.ply` starting mesh, reference model,
    or personal 3D scan into the vault (from Printables, Thingiverse, MorphoSource,
    Scan The World, Sketchfab, Cults, or your own scanner). Never blocks unless
    `strict_cc0=True` is explicitly passed.
    """
    lic, usage_note = normalize_donor_license(license_str, source_url=source_url, strict_cc0=strict_cc0)
    root = find_vault_root(vault_root)
    slug = _slugify(title)
    item_dir = root / category / f"local_{slug}"
    item_dir.mkdir(parents=True, exist_ok=True)
    stl_out = item_dir / f"{slug}_norm{int(target_span_mm)}.stl"
    info = ingest_mesh_to_normalized_stl(Path(mesh_path), stl_out, target_span_mm=target_span_mm)
    if render_preview:
        render_donor_contact_sheet(stl_out, item_dir / "contact_sheet_clay.jpg", f"LOCAL ({lic}): {title}")
    prov = DonorProvenance(
        donor_id=f"local:{slug}",
        source="local",
        title=title,
        license=lic,
        category=category,
        source_url=source_url or str(Path(mesh_path).resolve()),
        authors=authors or "@CosplayDad3D",
        raw_triangles=info["tris"],
        norm_dims_mm=info["norm_dims_mm"],
        stl_path=str(stl_out),
        extra={
            "usage_note": usage_note,
            "qa_summary": {k: info["qa"].get(k) for k in ("open_edges", "nonmanifold_edges", "islands", "is_closed_manifold")},
        },
    )
    prov.save(item_dir / "provenance.json")
    return prov


def register_nih3d_scan(
    mesh_path: Path,
    nih_entry_id: str,
    title: str,
    license_str: str = "CC0-1.0",
    category: str = "medical",
    vault_root: Optional[Path] = None,
    target_span_mm: float = 150.0,
    render_preview: bool = False,
    strict_cc0: bool = False,
) -> DonorProvenance:
    """
    Register a medical or anatomical STL/GLB/OBJ downloaded from NIH 3D
    (`https://3d.nih.gov/entries/<nih_entry_id>`). Records license & usage note
    in `provenance.json` (pass `strict_cc0=True` to reject non-CC0 entries).
    """
    clean_id = nih_entry_id.strip().upper()
    src_url = f"https://3d.nih.gov/entries/{clean_id}"
    lic, usage_note = normalize_donor_license(license_str, source_url=src_url, strict_cc0=strict_cc0)
    root = find_vault_root(vault_root)
    slug = _slugify(f"{clean_id}_{title}")
    item_dir = root / category / f"nih3d_{slug}"
    item_dir.mkdir(parents=True, exist_ok=True)
    stl_out = item_dir / f"{slug}_norm{int(target_span_mm)}.stl"
    info = ingest_mesh_to_normalized_stl(Path(mesh_path), stl_out, target_span_mm=target_span_mm)
    if render_preview:
        render_donor_contact_sheet(stl_out, item_dir / "contact_sheet_clay.jpg", f"NIH 3D ({lic}): {title} [{clean_id}]")
    prov = DonorProvenance(
        donor_id=f"nih3d:{clean_id}",
        source="nih3d",
        title=title,
        license=lic,
        category=category,
        source_url=src_url,
        authors="NIH 3D (National Institutes of Health)",
        raw_triangles=info["tris"],
        norm_dims_mm=info["norm_dims_mm"],
        stl_path=str(stl_out),
        extra={
            "nih_entry_id": clean_id,
            "usage_note": usage_note,
            "qa_summary": {k: info["qa"].get(k) for k in ("open_edges", "nonmanifold_edges", "islands", "is_closed_manifold")},
        },
    )
    prov.save(item_dir / "provenance.json")
    return prov
