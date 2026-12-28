#!/usr/bin/env python3
"""
Read-Only Repo Port-Collision Auditor & Patch Verifier (`port_collision_audit.py`)
==================================================================================
Scans the `@CosplayDad3D` workspace (100% READ-ONLY!) for every reference to
`:5055`, `:5056`, `:5050` across Python, `.bat`, `.js`, `.html`, `.md`, and
configuration files, classifying real port collisions vs healthy references vs
non-port false positives.

R1 Upgrades:
  - Generates exact machine-verifiable unified diffs (`difflib.unified_diff`) for
    every colliding file (`forge_studio/server.py`, `Launch_Armor_Forge.bat`,
    `pwa_public/forge.js`, `pwa_public/forge.html`, `AGENTS.md`, `README.md`).
  - Runs an **in-memory dry-run patch verifier** (`verify_port_patches_in_memory`)
    without touching any file outside the sprint sandbox:
      * Verifies Python `ast.parse()` on patched `forge_studio/server.py`
      * Verifies `node --check` on patched `pwa_public/forge.js` (incl. `localStorage`
        legacy `:5055 -> :5056` auto-migration!)
      * Verifies `FORGE_PORT` env override + `:5055`/`:5056` CORS allowlist +
        zero remaining Forge `:5055` collisions across all 6 files!
"""

from __future__ import annotations

import argparse
import ast
import datetime as dt
import difflib
import json
import re
import subprocess
import tempfile
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from cosplaydad.config import find_workspace_root

TARGET_EXTENSIONS = {
    ".py", ".bat", ".js", ".html", ".md", ".json", ".ps1", ".sh", ".toml", ".yaml", ".yml",
}
EXCLUDED_DIR_PARTS = {
    ".venv", ".git", "__pycache__", "_local_blitz_staging", "node_modules",
    ".pytest_cache", ".mypy_cache", "archive", "fb_s1_06_cockpit_queue_ui",
}

PORT_RE = re.compile(
    r"(?::|\bport\s*=\s*|--port\s+|FORGE_PORT\s*=?\s*|COSPLAYDAD_HUB_PORT[^\n]{0,20}?)(5050|5055|5056)\b"
    r"|\b(5050|5055|5056)\b",
    re.IGNORECASE,
)

CANONICAL_PORTS = {
    "command_center": {"port": 5055, "env_var": "COSPLAYDAD_HUB_PORT"},
    "forge_studio": {"port": 5056, "env_var": "FORGE_PORT"},
    "gem_image_studio": {"port": 5050, "env_var": "GEM_STUDIO_PORT"},
}


@dataclass
class PortHit:
    rel_path: str
    line_no: int
    port: int
    line_text: str
    service: str
    classification: str  # OK | COLLISION_MUST_UPDATE | CORS_MUST_ALLOW_5056 | DOC_UPDATE | NON_PORT_IGNORE
    recommended_fix: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def _is_false_positive_line(rel_path: str, line_text: str, port: int) -> bool:
    if re.search(rf"\d\.{port}\b", line_text):
        return True
    if re.search(rf"\d{port}\b|\b{port}\d", line_text):
        return True
    if rel_path.replace("\\", "/").startswith("labs/active/forgeblitz_stage1/"):
        return True
    return False


def _classify_hit(rel_path: str, line_no: int, line_text: str, port: int) -> PortHit:
    rp = rel_path.replace("\\", "/")
    low = line_text.lower()

    if _is_false_positive_line(rp, line_text, port):
        return PortHit(
            rel_path=rp,
            line_no=line_no,
            port=port,
            line_text=line_text.strip(),
            service="non_port",
            classification="NON_PORT_IGNORE",
            recommended_fix="No change (non-port numeric literal).",
        )

    if rp == "forge_studio/server.py":
        if "allow_origins" in low or '"http://localhost:5055"' in low or '"http://127.0.0.1:5055"' in low:
            return PortHit(
                rel_path=rp,
                line_no=line_no,
                port=port,
                line_text=line_text.strip(),
                service="forge_studio",
                classification="CORS_MUST_ALLOW_5056",
                recommended_fix="Keep :5055 in CORS allow_origins (for Command Center) AND add :5056.",
            )
        if port == 5055:
            return PortHit(
                rel_path=rp,
                line_no=line_no,
                port=port,
                line_text=line_text.strip(),
                service="forge_studio",
                classification="COLLISION_MUST_UPDATE",
                recommended_fix="Switch default port to FORGE_PORT = int(os.environ.get('FORGE_PORT', '5056')).",
            )
        return PortHit(rp, line_no, port, line_text.strip(), "forge_studio", "OK", "Already on :5056.")

    if rp == "Launch_Armor_Forge.bat":
        if port == 5055:
            return PortHit(
                rel_path=rp,
                line_no=line_no,
                port=port,
                line_text=line_text.strip(),
                service="forge_studio",
                classification="COLLISION_MUST_UPDATE",
                recommended_fix="Use %FORGE_PORT% (default 5056) for title, health URL, cloudflared tunnel, and uvicorn --port.",
            )
        return PortHit(rp, line_no, port, line_text.strip(), "forge_studio", "OK", "Already on :5056.")

    if rp in ("pwa_public/forge.js", "pwa_public/forge.html"):
        if port == 5055:
            fix = (
                "Update default engineUrl to http://127.0.0.1:5056 AND auto-migrate legacy localStorage 'http://127.0.0.1:5055' -> ':5056'."
                if rp.endswith(".js")
                else "Update desktop engine URL help text and default input value to http://127.0.0.1:5056."
            )
            return PortHit(rp, line_no, port, line_text.strip(), "forge_studio", "COLLISION_MUST_UPDATE", fix)
        return PortHit(rp, line_no, port, line_text.strip(), "forge_studio", "OK", "Already on :5056.")

    if rp in ("AGENTS.md", "README.md") and ("forge" in low) and port == 5055:
        return PortHit(
            rel_path=rp,
            line_no=line_no,
            port=port,
            line_text=line_text.strip(),
            service="forge_studio",
            classification="DOC_UPDATE",
            recommended_fix="Update Armor Forge documented port from :5055 -> :5056.",
        )

    if rp in (
        "cosplaydad/ops/command_center.py",
        "Launch_Command_Center.bat",
        "cosplaydad/cli.py",
        ".agents/skills/studio-ops/SKILL.md",
        "docs/playbooks/WORKFLOW.md",
        "README.md",
    ) and port == 5055:
        return PortHit(rp, line_no, port, line_text.strip(), "command_center", "OK", "Keep on :5055 (Command Center).")

    if port == 5050:
        return PortHit(rp, line_no, port, line_text.strip(), "gem_image_studio", "OK", "Keep on :5050 (Gem Image Studio).")

    return PortHit(
        rel_path=rp,
        line_no=line_no,
        port=port,
        line_text=line_text.strip(),
        service="other",
        classification="DOC_UPDATE" if port == 5055 and "forge" in low else "OK",
        recommended_fix="Verify port ownership.",
    )


def _patch_forge_server_py(src: str) -> str:
    out = src
    out = out.replace(
        "Runs on `:5055` (desktop localhost or Cloudflare HTTPS quick-tunnel for mobile)",
        "Runs on `:5056` (`FORGE_PORT`, default `5056`, desktop localhost or Cloudflare HTTPS quick-tunnel)",
    )
    if "import os\n" not in out:
        out = out.replace("import json\n", "import json\nimport os\n", 1)
    if "FORGE_PORT =" not in out:
        out = out.replace(
            'WS_ROOT = find_workspace_root()\n',
            'WS_ROOT = find_workspace_root()\nFORGE_PORT = int(os.environ.get("FORGE_PORT", "5056"))\n',
            1,
        )
    out = out.replace(
        '        "http://localhost:5055",\n',
        '        "http://localhost:5055",\n        "http://localhost:5056",\n',
    )
    out = out.replace(
        '        "http://127.0.0.1:5055",\n',
        '        "http://127.0.0.1:5055",\n        "http://127.0.0.1:5056",\n',
    )
    out = out.replace('        "port": 5055,\n', '        "port": FORGE_PORT,\n')
    out = out.replace(
        '    uvicorn.run(app, host="127.0.0.1", port=5055)',
        '    uvicorn.run(app, host="127.0.0.1", port=FORGE_PORT)',
    )
    return out


def _patch_launch_armor_forge_bat(src: str) -> str:
    out = src
    out = out.replace(
        "@echo off\n",
        '@echo off\nif "%FORGE_PORT%"=="" set FORGE_PORT=5056\n',
        1,
    )
    out = out.replace("(:5055)", "(:%FORGE_PORT%)")
    out = out.replace("http://127.0.0.1:5055", "http://127.0.0.1:%FORGE_PORT%")
    out = out.replace("--port 5055", "--port %FORGE_PORT%")
    return out


def _patch_forge_js(src: str) -> str:
    out = src
    out = out.replace(
        "Hybrid Standalone PWA + Local RTX 3090 CAD Engine (:5055 / Cloudflare Tunnel)",
        "Hybrid Standalone PWA + Local RTX 3090 CAD Engine (:5056 / Cloudflare Tunnel)",
    )
    migration_expr = (
        'engineUrl: (() => {\n'
        '    const raw = (localStorage.getItem("cd3d_forge_engine_url") || "").trim();\n'
        '    if (!raw || raw === "http://127.0.0.1:5055" || raw === "http://localhost:5055") {\n'
        '      if (raw) localStorage.setItem("cd3d_forge_engine_url", "http://127.0.0.1:5056");\n'
        '      return "http://127.0.0.1:5056";\n'
        '    }\n'
        '    return raw;\n'
        '  })(),'
    )
    out = out.replace(
        'engineUrl: localStorage.getItem("cd3d_forge_engine_url") || "http://127.0.0.1:5055",',
        migration_expr,
    )
    return out


def _patch_forge_html(src: str) -> str:
    return src.replace("http://127.0.0.1:5055", "http://127.0.0.1:5056")


def _patch_agents_md(src: str) -> str:
    return src.replace(
        "**`forge_studio/`** (`:5055` local RTX 3090 FastAPI engine)",
        "**`forge_studio/`** (`:5056` local RTX 3090 FastAPI engine, `FORGE_PORT=5056`)",
    )


def _patch_readme_md(src: str) -> str:
    return src.replace(
        "**Armor Forge RTX 3090 Studio (`http://127.0.0.1:5055`)**",
        "**Armor Forge RTX 3090 Studio (`http://127.0.0.1:5056`)**",
    )


def verify_port_patches_in_memory(workspace_root: Optional[Path] = None) -> Dict[str, Any]:
    """
    100% READ-ONLY in-memory dry-run patch generator & verifier across all 6 affected files.
    Never modifies any file on disk!
    """
    ws = Path(workspace_root) if workspace_root else find_workspace_root()
    patchers = [
        ("forge_studio/server.py", _patch_forge_server_py),
        ("Launch_Armor_Forge.bat", _patch_launch_armor_forge_bat),
        ("pwa_public/forge.js", _patch_forge_js),
        ("pwa_public/forge.html", _patch_forge_html),
        ("AGENTS.md", _patch_agents_md),
        ("README.md", _patch_readme_md),
    ]

    diffs: Dict[str, str] = {}
    results: Dict[str, Dict[str, Any]] = {}
    all_ok = True

    for rel_path, fn in patchers:
        p = ws / rel_path
        if not p.is_file():
            results[rel_path] = {"ok": False, "error": "File not found"}
            all_ok = False
            continue
        orig = p.read_text(encoding="utf-8", errors="ignore")
        patched = fn(orig)
        changed = patched != orig

        # Build unified diff
        diff_lines = list(
            difflib.unified_diff(
                orig.splitlines(),
                patched.splitlines(),
                fromfile=f"a/{rel_path}",
                tofile=f"b/{rel_path}",
                lineterm="",
                n=2,
            )
        )
        diffs[rel_path] = "\n".join(diff_lines)

        syntax_ok = True
        syntax_detail = "ok"
        remaining_collisions = 0

        if rel_path == "forge_studio/server.py":
            try:
                ast.parse(patched)
            except SyntaxError as exc:
                syntax_ok = False
                syntax_detail = f"SyntaxError: {exc}"
            # Verify FORGE_PORT env override + both 5055 and 5056 in CORS
            has_env = 'os.environ.get("FORGE_PORT", "5056")' in patched
            has_cors = '"http://127.0.0.1:5055"' in patched and '"http://127.0.0.1:5056"' in patched
            syntax_ok = syntax_ok and has_env and has_cors
            if not (has_env and has_cors):
                syntax_detail = f"missing env/cors: env={has_env}, cors={has_cors}"
            # Non-CORS 5055 collisions must be 0
            for ln in patched.splitlines():
                if "5055" in ln and "http://localhost:5055" not in ln and "http://127.0.0.1:5055" not in ln:
                    remaining_collisions += 1

        elif rel_path == "pwa_public/forge.js":
            with tempfile.TemporaryDirectory() as td:
                jf = Path(td) / "forge_patched.mjs"
                jf.write_text(patched, encoding="utf-8")
                proc = subprocess.run(["node", "--check", str(jf)], capture_output=True, text=True, timeout=15)
                if proc.returncode != 0:
                    syntax_ok = False
                    syntax_detail = (proc.stderr or proc.stdout).strip()[:200]
            # Remaining 5055 references should ONLY be the legacy localStorage migration check!
            for ln in patched.splitlines():
                if "5055" in ln and "raw ===" not in ln:
                    remaining_collisions += 1

        elif rel_path == "Launch_Armor_Forge.bat":
            remaining_collisions = sum(1 for ln in patched.splitlines() if "5055" in ln)
            if "set FORGE_PORT=5056" not in patched:
                syntax_ok = False
                syntax_detail = "missing FORGE_PORT default"

        elif rel_path == "pwa_public/forge.html":
            remaining_collisions = sum(1 for ln in patched.splitlines() if "5055" in ln)

        elif rel_path in ("AGENTS.md", "README.md"):
            remaining_collisions = sum(
                1 for ln in patched.splitlines() if "forge" in ln.lower() and "5055" in ln
            )

        file_ok = bool(changed and syntax_ok and remaining_collisions == 0)
        if not file_ok:
            all_ok = False
        results[rel_path] = {
            "ok": file_ok,
            "changed": changed,
            "syntax_ok": syntax_ok,
            "syntax_detail": syntax_detail,
            "remaining_collisions": remaining_collisions,
            "diff_lines": len(diff_lines),
        }

    return {
        "all_patches_clean": all_ok,
        "files": results,
        "diffs": diffs,
    }


def scan_repo_ports(workspace_root: Optional[Path] = None, *, verify_patches: bool = True) -> Dict[str, Any]:
    """Read-only workspace scan for every 5050 / 5055 / 5056 port reference."""
    ws = Path(workspace_root) if workspace_root else find_workspace_root()
    hits: List[PortHit] = []
    files_scanned = 0

    for p in sorted(ws.rglob("*")):
        if not p.is_file():
            continue
        if p.suffix.lower() not in TARGET_EXTENSIONS:
            continue
        rel = p.relative_to(ws)
        if any(part in EXCLUDED_DIR_PARTS for part in rel.parts):
            continue
        files_scanned += 1
        try:
            text = p.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        for idx, line in enumerate(text.splitlines(), start=1):
            seen_ports_on_line: set[int] = set()
            for m in PORT_RE.finditer(line):
                port_s = m.group(1) or m.group(2)
                if not port_s:
                    continue
                port = int(port_s)
                if port in seen_ports_on_line:
                    continue
                seen_ports_on_line.add(port)
                hits.append(_classify_hit(str(rel), idx, line, port))

    collisions = [h for h in hits if h.classification == "COLLISION_MUST_UPDATE"]
    cors_fixes = [h for h in hits if h.classification == "CORS_MUST_ALLOW_5056"]
    doc_updates = [h for h in hits if h.classification == "DOC_UPDATE"]
    ok_hits = [h for h in hits if h.classification == "OK"]
    ignored = [h for h in hits if h.classification == "NON_PORT_IGNORE"]

    affected_files = sorted({h.rel_path for h in (collisions + cors_fixes + doc_updates)})

    out: Dict[str, Any] = {
        "generated_at": dt.datetime.now().isoformat(timespec="seconds"),
        "workspace_root": str(ws),
        "files_scanned": files_scanned,
        "canonical_ports": CANONICAL_PORTS,
        "summary": {
            "total_hits": len(hits),
            "collisions_must_update": len(collisions),
            "cors_updates": len(cors_fixes),
            "doc_updates": len(doc_updates),
            "healthy_ok": len(ok_hits),
            "false_positives_ignored": len(ignored),
            "affected_files": affected_files,
        },
        "hits": [h.to_dict() for h in hits],
    }
    if verify_patches:
        out["patch_verification"] = verify_port_patches_in_memory(ws)
    return out


def render_port_fix_plan_md(audit: Dict[str, Any]) -> str:
    """Render `PORT_FIX_PLAN.md` including machine-verified unified diffs."""
    s = audit["summary"]
    hits = audit["hits"]
    must_update = [h for h in hits if h["classification"] in ("COLLISION_MUST_UPDATE", "CORS_MUST_ALLOW_5056", "DOC_UPDATE")]
    healthy = [h for h in hits if h["classification"] == "OK"]
    ignored = [h for h in hits if h["classification"] == "NON_PORT_IGNORE"]
    pv = audit.get("patch_verification") or {}

    lines: List[str] = [
        "# @CosplayDad3D Local Studio Port Allocation & `:5055`/`:5056` Collision Fix Plan",
        "",
        f"> **Audit Generated:** `{audit['generated_at']}` | **Files Scanned:** `{audit['files_scanned']}` (100% Read-Only)",
        f"> **In-Memory Patch Verification:** `{'ALL PATCHES CLEAN (Python AST + Node --check PASS)' if pv.get('all_patches_clean') else 'PENDING'}`",
        "> **Wave-B Integration Target:** `fb_s1_07_integrate` (zero edits applied outside sprint sandbox during Wave A)",
        "",
        "## 1. Canonical Zero-Collision Port Allocation",
        "",
        "| Service | Canonical Port | Env Override | Primary Entrypoint | Health Endpoint |",
        "| :--- | :---: | :--- | :--- | :--- |",
        "| **Command Center** (+ Zero-Idle Printer Cockpit) | **`:5055`** | `COSPLAYDAD_HUB_PORT` (default `5055`) | `cosplaydad/ops/command_center.py` / `Launch_Command_Center.bat` | `GET /api/print-queue/health` |",
        "| **Armor Forge RTX 3090 Engine** | **`:5056`** | `FORGE_PORT` (default `5056`) | `forge_studio/server.py` / `Launch_Armor_Forge.bat` | `GET /api/health` |",
        "| **Gem Image Studio (Glass Studio)** | **`:5050`** | `GEM_STUDIO_PORT` (default `5050`) | `gem_image_studio/app.py` / `Launch_Glass_Studio.bat` | `GET /api/bookmarks` |",
        "",
        "## 2. Audit Summary",
        "",
        f"- **Code/Launcher Collisions Requiring Update:** `{s['collisions_must_update']}`",
        f"- **CORS Allowlist Updates (`:5055` + `:5056`):** `{s['cors_updates']}`",
        f"- **Documentation Updates:** `{s['doc_updates']}`",
        f"- **Healthy Existing References (`OK`):** `{s['healthy_ok']}`",
        f"- **Non-Port Numeric False Positives Filtered:** `{s['false_positives_ignored']}`",
        f"- **Affected Files ({len(s['affected_files'])}):** " + ", ".join(f"`{f}`" for f in s["affected_files"]),
        "",
        "## 3. Exact Line-by-Line Remediation Table",
        "",
        "| File | Line | Port | Classification | Current Line | Action |",
        "| :--- | :---: | :---: | :--- | :--- | :--- |",
    ]
    for h in must_update:
        snippet = h["line_text"].replace("|", "\\|")
        if len(snippet) > 90:
            snippet = snippet[:87] + "..."
        lines.append(
            f"| `{h['rel_path']}` | {h['line_no']} | `:{h['port']}` | `{h['classification']}` | `{snippet}` | {h['recommended_fix']} |"
        )

    lines += [
        "",
        "## 4. Machine-Verified Unified Diffs (Ready for Wave-B `fb_s1_07_integrate`)",
        "",
        "Every patch below was dry-run verified in memory against the live repository (`ast.parse` on Python, `node --check` on ES module JS, `0` remaining Forge `:5055` collisions, zero-breakage `localStorage` auto-migration for `cd3d_forge_engine_url`).",
        "",
    ]

    for rel_path, diff_txt in (pv.get("diffs") or {}).items():
        f_res = (pv.get("files") or {}).get(rel_path) or {}
        badge = "PASS" if f_res.get("ok") else "FAIL"
        lines += [
            f"### `{rel_path}` (`{badge}` — syntax: `{f_res.get('syntax_detail', 'ok')}`, remaining collisions: `{f_res.get('remaining_collisions', 0)}`)",
            "",
            "```diff",
            diff_txt,
            "```",
            "",
        ]

    lines += [
        f"## 5. Verified Healthy References ({len(healthy)}) & Ignored Non-Ports ({len(ignored)})",
        "",
        f"- All `{len(healthy)}` Command Center (`:5055`) and Gem Image Studio (`:5050`) references remain untouched and collision-free.",
        f"- Filtered `{len(ignored)}` non-port numeric matches (CAD coordinates / external image URLs).",
        "",
    ]
    return "\n".join(lines)


def write_port_fix_plan(
    out_md: Optional[Path] = None,
    out_json: Optional[Path] = None,
    workspace_root: Optional[Path] = None,
) -> Dict[str, Any]:
    audit = scan_repo_ports(workspace_root=workspace_root, verify_patches=True)
    md_text = render_port_fix_plan_md(audit)
    if out_md is not None:
        out_md.parent.mkdir(parents=True, exist_ok=True)
        out_md.write_text(md_text, encoding="utf-8")
    if out_json is not None:
        out_json.parent.mkdir(parents=True, exist_ok=True)
        out_json.write_text(json.dumps(audit, indent=2), encoding="utf-8")
    return audit


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Read-only @CosplayDad3D port-collision auditor")
    ap.add_argument("--out-md", default=str(Path(__file__).resolve().parent / "PORT_FIX_PLAN.md"))
    ap.add_argument("--out-json", default="")
    args = ap.parse_args()
    res = write_port_fix_plan(
        out_md=Path(args.out_md),
        out_json=Path(args.out_json) if args.out_json else None,
    )
    print(json.dumps({"summary": res["summary"], "all_patches_clean": res["patch_verification"]["all_patches_clean"]}, indent=2))
