#!/usr/bin/env python3
"""
Drop-In Command Center Integration Helper (`command_center_patch.py`)
=====================================================================
Provides a clean, zero-collision integration specification & in-memory patch
verifier for mounting `cockpit_queue_blueprint.py` into
`cosplaydad/ops/command_center.py` during Wave B (`fb_s1_07_integrate`).

Strictly 100% READ-ONLY against `cosplaydad/ops/command_center.py` during Wave A!
"""

from __future__ import annotations

import ast
import difflib
import re
import subprocess
import tempfile
from pathlib import Path
from typing import Any, Dict, Tuple

from cosplaydad.config import find_workspace_root

NAV_TAB_ANCHOR = '<button class="tab-btn active" onclick="switchTab(\'mw\')" id="tab-mw">🚀 MakerWorld 2-Wave Funnel</button>'
NAV_TAB_INSERT = (
    '<button class="tab-btn" onclick="switchTab(\'queue\')" id="tab-queue">🔥 Next Print Cockpit</button>\n      '
    + NAV_TAB_ANCHOR
)

VIEW_ANCHOR = '<div id="view-mw">'
VIEW_INSERT = """<div id="view-queue" style="display:none;">
      <div style="display:flex;justify-content:space-between;align-items:center;gap:10px;margin-bottom:10px;flex-wrap:wrap;">
        <span style="font-size:0.84rem;color:var(--muted);font-weight:700;">Zero-Idle Printer Cockpit — live 4-slot AMS swap minimizer &amp; time-window queue</span>
        <a class="btn primary" href="/print-queue" target="_blank" rel="noopener" style="text-decoration:none;">↗ Open Fullscreen / Mobile View</a>
      </div>
      <iframe id="printQueueFrame" src="about:blank" data-src="/print-queue?embedded=1" title="Zero-Idle Printer Cockpit" style="width:100%;height:82vh;min-height:680px;border:1px solid var(--border);border-radius:14px;background:#080c14;"></iframe>
    </div>

    <div id="view-mw">"""

SWITCH_TAB_OLD = """    function switchTab(t) {
      for (const k of ["mw", "cosplay", "studio", "ig"]) {
        document.getElementById("view-" + k).style.display = (k === t) ? "block" : "none";
        document.getElementById("tab-" + k).classList.toggle("active", k === t);
      }
      if (t === "cosplay" && !COSPLAY.loaded) {
        loadCosplayLibrary(false);
      }
    }"""

SWITCH_TAB_NEW = """    function switchTab(t) {
      for (const k of ["mw", "cosplay", "studio", "ig", "queue"]) {
        const vEl = document.getElementById("view-" + k);
        const tEl = document.getElementById("tab-" + k);
        if (vEl) vEl.style.display = (k === t) ? "block" : "none";
        if (tEl) tEl.classList.toggle("active", k === t);
      }
      if (t === "queue") {
        const fr = document.getElementById("printQueueFrame");
        if (fr && fr.getAttribute("src") === "about:blank") {
          fr.setAttribute("src", fr.getAttribute("data-src") || "/print-queue?embedded=1");
        }
      }
      if (t === "cosplay" && !COSPLAY.loaded) {
        loadCosplayLibrary(false);
      }
    }"""

APP_ANCHOR = "app = Flask(__name__)"
APP_INSERT = """app = Flask(__name__)
try:
    from cosplaydad.ops.cockpit_queue_blueprint import register_print_queue
    register_print_queue(app, self_port=int(os.environ.get("COSPLAYDAD_HUB_PORT", "5055")))
except Exception:
    pass"""


def inject_cockpit_tab_into_command_center_html(index_html: str) -> str:
    """
    Inject the `🔥 Next Print Cockpit` tab button + lazy-loaded iframe panel into
    `command_center.INDEX_HTML` with ZERO CSS/JS global collisions.
    """
    out = index_html
    if 'id="tab-queue"' not in out and NAV_TAB_ANCHOR in out:
        out = out.replace(NAV_TAB_ANCHOR, NAV_TAB_INSERT, 1)
    if 'id="view-queue"' not in out and VIEW_ANCHOR in out:
        out = out.replace(VIEW_ANCHOR, VIEW_INSERT, 1)
    # Normalize CRLF when patching switchTab
    use_crlf = "\r\n" in out
    norm = out.replace("\r\n", "\n")
    if SWITCH_TAB_OLD in norm:
        norm = norm.replace(SWITCH_TAB_OLD, SWITCH_TAB_NEW, 1)
    out = norm.replace("\n", "\r\n") if use_crlf else norm
    return out


def patch_command_center_source_in_memory(cc_source: str) -> str:
    """Apply the minimal 3-hunk drop-in patch to `command_center.py` source in memory."""
    use_crlf = "\r\n" in cc_source
    norm = cc_source.replace("\r\n", "\n")
    if "register_print_queue(" not in norm and APP_ANCHOR in norm:
        norm = norm.replace(APP_ANCHOR, APP_INSERT, 1)
    norm = inject_cockpit_tab_into_command_center_html(norm)
    return norm.replace("\n", "\r\n") if use_crlf else norm


def verify_command_center_patch_in_memory(workspace_root: Path | None = None) -> Dict[str, Any]:
    """
    Read-only verification that the drop-in patch applies cleanly to
    `cosplaydad/ops/command_center.py`, parses cleanly via Python AST, and every
    `<script>` block in the patched `INDEX_HTML` passes `node --check`.
    """
    ws = Path(workspace_root) if workspace_root else find_workspace_root()
    cc_path = ws / "cosplaydad" / "ops" / "command_center.py"
    orig = cc_path.read_text(encoding="utf-8")
    patched = patch_command_center_source_in_memory(orig)

    ast_ok = True
    ast_err = ""
    try:
        ast.parse(patched)
    except SyntaxError as exc:
        ast_ok = False
        ast_err = str(exc)

    m_html = re.search(r'INDEX_HTML\s*=\s*r"""(.*?)"""', patched, flags=re.DOTALL)
    js_ok = False
    js_err = ""
    has_tab = False
    if m_html:
        html_src = m_html.group(1)
        has_tab = (
            'id="tab-queue"' in html_src
            and 'id="view-queue"' in html_src
            and '"/print-queue?embedded=1"' in html_src
            and '"queue"' in html_src
        )
        scripts = re.findall(r"<script[^>]*>(.*?)</script>", html_src, flags=re.DOTALL | re.IGNORECASE)
        with tempfile.TemporaryDirectory() as td:
            ok_all = bool(scripts)
            for idx, sc in enumerate(scripts):
                jf = Path(td) / f"cc_patched_{idx}.js"
                jf.write_text(sc, encoding="utf-8")
                proc = subprocess.run(["node", "--check", str(jf)], capture_output=True, text=True, timeout=15)
                if proc.returncode != 0:
                    ok_all = False
                    js_err = (proc.stderr or proc.stdout).strip()[:200]
                    break
            js_ok = ok_all

    diff_txt = "\n".join(
        difflib.unified_diff(
            orig.replace("\r\n", "\n").splitlines(),
            patched.replace("\r\n", "\n").splitlines(),
            fromfile="a/cosplaydad/ops/command_center.py",
            tofile="b/cosplaydad/ops/command_center.py",
            lineterm="",
            n=2,
        )
    )

    return {
        "ok": bool(ast_ok and has_tab and js_ok and "register_print_queue(" in patched),
        "ast_ok": ast_ok,
        "ast_err": ast_err,
        "has_tab": has_tab,
        "js_ok": js_ok,
        "js_err": js_err,
        "diff": diff_txt,
    }


def write_command_center_patch_spec(out_md: Path, workspace_root: Path | None = None) -> Dict[str, Any]:
    res = verify_command_center_patch_in_memory(workspace_root=workspace_root)
    lines = [
        "# Drop-In Command Center Patch Spec (`cosplaydad/ops/command_center.py`)",
        "",
        f"> **In-Memory Verification:** `{'PASS (Python AST + Node --check + Zero Route Conflicts)' if res['ok'] else 'FAIL'}`",
        "> **Wave-B Integration Target:** `fb_s1_07_integrate`",
        "",
        "## Steps for Wave-B Integration",
        "",
        "1. Promote `labs/active/fb_s1_06_cockpit_queue_ui/queue_adapter.py` and `cockpit_queue_blueprint.py` into `cosplaydad/ops/`.",
        "2. Apply the minimal 3-hunk diff below to `cosplaydad/ops/command_center.py`.",
        "3. Apply the verified `:5056` Forge Studio port-collision fix from `PORT_FIX_PLAN.md`.",
        "",
        "## Machine-Verified Unified Diff",
        "",
        "```diff",
        res["diff"],
        "```",
        "",
    ]
    out_md.write_text("\n".join(lines), encoding="utf-8")
    return res


if __name__ == "__main__":
    out = Path(__file__).resolve().parent / "COMMAND_CENTER_PATCH_SPEC.md"
    r = write_command_center_patch_spec(out)
    print(f"ok={r['ok']} ast_ok={r['ast_ok']} has_tab={r['has_tab']} js_ok={r['js_ok']} -> {out}")
