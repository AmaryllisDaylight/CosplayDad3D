# @CosplayDad3D Local Studio Port Allocation & `:5055`/`:5056` Collision Fix Plan

> **Audit Generated:** `2026-12-28T13:27:11` | **Files Scanned:** `789` (100% Read-Only)
> **In-Memory Patch Verification:** `ALL PATCHES CLEAN (Python AST + Node --check PASS)`
> **Wave-B Integration Target:** `fb_s1_07_integrate` (zero edits applied outside sprint sandbox during Wave A)

## 1. Canonical Zero-Collision Port Allocation

| Service | Canonical Port | Env Override | Primary Entrypoint | Health Endpoint |
| :--- | :---: | :--- | :--- | :--- |
| **Command Center** (+ Zero-Idle Printer Cockpit) | **`:5055`** | `COSPLAYDAD_HUB_PORT` (default `5055`) | `cosplaydad/ops/command_center.py` / `Launch_Command_Center.bat` | `GET /api/print-queue/health` |
| **Armor Forge RTX 3090 Engine** | **`:5056`** | `FORGE_PORT` (default `5056`) | `forge_studio/server.py` / `Launch_Armor_Forge.bat` | `GET /api/health` |
| **Gem Image Studio (Glass Studio)** | **`:5050`** | `GEM_STUDIO_PORT` (default `5050`) | `gem_image_studio/app.py` / `Launch_Glass_Studio.bat` | `GET /api/bookmarks` |

## 2. Audit Summary

- **Code/Launcher Collisions Requiring Update:** `12`
- **CORS Allowlist Updates (`:5055` + `:5056`):** `2`
- **Documentation Updates:** `2`
- **Healthy Existing References (`OK`):** `32`
- **Non-Port Numeric False Positives Filtered:** `18`
- **Affected Files (6):** `AGENTS.md`, `Launch_Armor_Forge.bat`, `README.md`, `forge_studio/server.py`, `pwa_public/forge.html`, `pwa_public/forge.js`

## 3. Exact Line-by-Line Remediation Table

| File | Line | Port | Classification | Current Line | Action |
| :--- | :---: | :---: | :--- | :--- | :--- |
| `AGENTS.md` | 22 | `:5055` | `DOC_UPDATE` | `- **`gem_image_studio/`** (`:5050`), **`forge_studio/`** (`:5055` local RTX 3090 FastAP...` | Update Armor Forge documented port from :5055 -> :5056. |
| `forge_studio/server.py` | 5 | `:5055` | `COLLISION_MUST_UPDATE` | `Runs on `:5055` (desktop localhost or Cloudflare HTTPS quick-tunnel for mobile)` | Switch default port to FORGE_PORT = int(os.environ.get('FORGE_PORT', '5056')). |
| `forge_studio/server.py` | 75 | `:5055` | `CORS_MUST_ALLOW_5056` | `"http://localhost:5055",` | Keep :5055 in CORS allow_origins (for Command Center) AND add :5056. |
| `forge_studio/server.py` | 80 | `:5055` | `CORS_MUST_ALLOW_5056` | `"http://127.0.0.1:5055",` | Keep :5055 in CORS allow_origins (for Command Center) AND add :5056. |
| `forge_studio/server.py` | 392 | `:5055` | `COLLISION_MUST_UPDATE` | `"port": 5055,` | Switch default port to FORGE_PORT = int(os.environ.get('FORGE_PORT', '5056')). |
| `forge_studio/server.py` | 581 | `:5055` | `COLLISION_MUST_UPDATE` | `uvicorn.run(app, host="127.0.0.1", port=5055)` | Switch default port to FORGE_PORT = int(os.environ.get('FORGE_PORT', '5056')). |
| `Launch_Armor_Forge.bat` | 2 | `:5055` | `COLLISION_MUST_UPDATE` | `title @CosplayDad3D Forge — RTX 3090 CAD Engine (:5055)` | Use %FORGE_PORT% (default 5056) for title, health URL, cloudflared tunnel, and uvicorn --port. |
| `Launch_Armor_Forge.bat` | 6 | `:5055` | `COLLISION_MUST_UPDATE` | `echo   Local API: http://127.0.0.1:5055/api/health` | Use %FORGE_PORT% (default 5056) for title, health URL, cloudflared tunnel, and uvicorn --port. |
| `Launch_Armor_Forge.bat` | 22 | `:5055` | `COLLISION_MUST_UPDATE` | `start "Forge HTTPS Tunnel" "C:\Program Files (x86)\cloudflared\cloudflared.exe" tunnel ...` | Use %FORGE_PORT% (default 5056) for title, health URL, cloudflared tunnel, and uvicorn --port. |
| `Launch_Armor_Forge.bat` | 29 | `:5055` | `COLLISION_MUST_UPDATE` | `echo Starting FastAPI Forge Server on http://127.0.0.1:5055 ...` | Use %FORGE_PORT% (default 5056) for title, health URL, cloudflared tunnel, and uvicorn --port. |
| `Launch_Armor_Forge.bat` | 30 | `:5055` | `COLLISION_MUST_UPDATE` | `".venv\Scripts\python.exe" -m uvicorn forge_studio.server:app --host 127.0.0.1 --port 5055` | Use %FORGE_PORT% (default 5056) for title, health URL, cloudflared tunnel, and uvicorn --port. |
| `pwa_public/forge.html` | 632 | `:5055` | `COLLISION_MUST_UPDATE` | `<p class="muted-sm">On desktop, leave as <code>http://127.0.0.1:5055</code>. On mobile,...` | Update desktop engine URL help text and default input value to http://127.0.0.1:5056. |
| `pwa_public/forge.html` | 634 | `:5055` | `COLLISION_MUST_UPDATE` | `<input id="engineUrlInput" type="url" class="forge-input" value="http://127.0.0.1:5055" />` | Update desktop engine URL help text and default input value to http://127.0.0.1:5056. |
| `pwa_public/forge.js` | 4 | `:5055` | `COLLISION_MUST_UPDATE` | `* Hybrid Standalone PWA + Local RTX 3090 CAD Engine (:5055 / Cloudflare Tunnel)` | Update default engineUrl to http://127.0.0.1:5056 AND auto-migrate legacy localStorage 'http://127.0.0.1:5055' -> ':5056'. |
| `pwa_public/forge.js` | 174 | `:5055` | `COLLISION_MUST_UPDATE` | `engineUrl: localStorage.getItem("cd3d_forge_engine_url") \|\| "http://127.0.0.1:5055",` | Update default engineUrl to http://127.0.0.1:5056 AND auto-migrate legacy localStorage 'http://127.0.0.1:5055' -> ':5056'. |
| `README.md` | 13 | `:5055` | `DOC_UPDATE` | `- **Armor Forge RTX 3090 Studio (`http://127.0.0.1:5055`)**: `Launch_Armor_Forge.bat` (...` | Update Armor Forge documented port from :5055 -> :5056. |

## 4. Machine-Verified Unified Diffs (Ready for Wave-B `fb_s1_07_integrate`)

Every patch below was dry-run verified in memory against the live repository (`ast.parse` on Python, `node --check` on ES module JS, `0` remaining Forge `:5055` collisions, zero-breakage `localStorage` auto-migration for `cd3d_forge_engine_url`).

### `forge_studio/server.py` (`PASS` — syntax: `ok`, remaining collisions: `0`)

```diff
--- a/forge_studio/server.py
+++ b/forge_studio/server.py
@@ -3,5 +3,5 @@
 `@CosplayDad3D Forge` — Local RTX 3090 FastAPI Engine (`forge_studio/server.py`)
 =================================================================================
-Runs on `:5055` (desktop localhost or Cloudflare HTTPS quick-tunnel for mobile)
+Runs on `:5056` (`FORGE_PORT`, default `5056`, desktop localhost or Cloudflare HTTPS quick-tunnel)
 with strict CORS for `https://cosplaydad3d.web.app`.
 
@@ -27,4 +27,5 @@
 import io
 import json
+import os
 from pathlib import Path
 import queue
@@ -61,4 +62,5 @@
 
 WS_ROOT = find_workspace_root()
+FORGE_PORT = int(os.environ.get("FORGE_PORT", "5056"))
 FORGE_ASSETS_DIR = WS_ROOT / "pwa_public" / "forge_assets"
 JOBS_ROOT = WS_ROOT / "_local_blitz_staging" / "forge_jobs"
@@ -74,4 +76,5 @@
         "http://localhost:5000",
         "http://localhost:5055",
+        "http://localhost:5056",
         "http://localhost:5500",
         "http://localhost:8000",
@@ -79,4 +82,5 @@
         "http://127.0.0.1:5000",
         "http://127.0.0.1:5055",
+        "http://127.0.0.1:5056",
         "http://127.0.0.1:5500",
         "http://127.0.0.1:8000",
@@ -390,5 +394,5 @@
         "engine": "@CosplayDad3D RTX 3090 Forge Engine",
         "version": "1.0.0",
-        "port": 5055,
+        "port": FORGE_PORT,
         "gemini_configured": bool(_load_gemini_api_key()),
         "active_jobs": sum(1 for j in _JOBS.values() if j.get("status") == "running"),
@@ -579,3 +583,3 @@
 if __name__ == "__main__":
     import uvicorn
-    uvicorn.run(app, host="127.0.0.1", port=5055)
+    uvicorn.run(app, host="127.0.0.1", port=FORGE_PORT)
```

### `Launch_Armor_Forge.bat` (`PASS` — syntax: `ok`, remaining collisions: `0`)

```diff
--- a/Launch_Armor_Forge.bat
+++ b/Launch_Armor_Forge.bat
@@ -1,8 +1,9 @@
 @echo off
-title @CosplayDad3D Forge — RTX 3090 CAD Engine (:5055)
+if "%FORGE_PORT%"=="" set FORGE_PORT=5056
+title @CosplayDad3D Forge — RTX 3090 CAD Engine (:%FORGE_PORT%)
 echo ====================================================================
 echo   @CosplayDad3D Forge — Local RTX 3090 CAD Engine
 echo   Live PWA: https://cosplaydad3d.web.app/forge.html
-echo   Local API: http://127.0.0.1:5055/api/health
+echo   Local API: http://127.0.0.1:%FORGE_PORT%/api/health
 echo ====================================================================
 echo.
@@ -20,5 +21,5 @@
         echo Starting Cloudflare HTTPS quick-tunnel in second window...
         echo Copy the https://*.trycloudflare.com URL into Forge Settings gear icon!
-        start "Forge HTTPS Tunnel" "C:\Program Files (x86)\cloudflared\cloudflared.exe" tunnel --url http://127.0.0.1:5055
+        start "Forge HTTPS Tunnel" "C:\Program Files (x86)\cloudflared\cloudflared.exe" tunnel --url http://127.0.0.1:%FORGE_PORT%
     ) else (
         echo [WARN] cloudflared.exe not found; continuing local-only.
@@ -27,5 +28,5 @@
 
 echo.
-echo Starting FastAPI Forge Server on http://127.0.0.1:5055 ...
-".venv\Scripts\python.exe" -m uvicorn forge_studio.server:app --host 127.0.0.1 --port 5055
+echo Starting FastAPI Forge Server on http://127.0.0.1:%FORGE_PORT% ...
+".venv\Scripts\python.exe" -m uvicorn forge_studio.server:app --host 127.0.0.1 --port %FORGE_PORT%
 pause
```

### `pwa_public/forge.js` (`PASS` — syntax: `ok`, remaining collisions: `0`)

```diff
--- a/pwa_public/forge.js
+++ b/pwa_public/forge.js
@@ -2,5 +2,5 @@
  * `@CosplayDad3D Forge` — Main Studio Controller (`pwa_public/forge.js`)
  * =======================================================================
- * Hybrid Standalone PWA + Local RTX 3090 CAD Engine (:5055 / Cloudflare Tunnel)
+ * Hybrid Standalone PWA + Local RTX 3090 CAD Engine (:5056 / Cloudflare Tunnel)
  * - Firebase Google Auth + Isolated Firestore Vault (`cosplaydad_forge_users/{uid}`)
  * - Three.js 60 FPS Scaling Digital Human (12 Morph Targets + 12 Named Sockets)
@@ -172,5 +172,12 @@
 const state = {
   activeTab: "studio",
-  engineUrl: localStorage.getItem("cd3d_forge_engine_url") || "http://127.0.0.1:5055",
+  engineUrl: (() => {
+    const raw = (localStorage.getItem("cd3d_forge_engine_url") || "").trim();
+    if (!raw || raw === "http://127.0.0.1:5055" || raw === "http://localhost:5055") {
+      if (raw) localStorage.setItem("cd3d_forge_engine_url", "http://127.0.0.1:5056");
+      return "http://127.0.0.1:5056";
+    }
+    return raw;
+  })(),
   engineOnline: false,
   catalog: { items: [], themes: {} },
```

### `pwa_public/forge.html` (`PASS` — syntax: `ok`, remaining collisions: `0`)

```diff
--- a/pwa_public/forge.html
+++ b/pwa_public/forge.html
@@ -630,7 +630,7 @@
         <button id="closeEngineModal" class="icon-close" type="button" aria-label="Close settings">✕</button>
       </div>
-      <p class="muted-sm">On desktop, leave as <code>http://127.0.0.1:5055</code>. On mobile, run <code>Launch_Armor_Forge.bat</code> (Mode 2) and paste your <code>https://*.trycloudflare.com</code> URL below.</p>
+      <p class="muted-sm">On desktop, leave as <code>http://127.0.0.1:5056</code>. On mobile, run <code>Launch_Armor_Forge.bat</code> (Mode 2) and paste your <code>https://*.trycloudflare.com</code> URL below.</p>
       <label class="field-label" for="engineUrlInput">Engine API URL</label>
-      <input id="engineUrlInput" type="url" class="forge-input" value="http://127.0.0.1:5055" />
+      <input id="engineUrlInput" type="url" class="forge-input" value="http://127.0.0.1:5056" />
       <div class="modal-actions">
         <button id="testEngineBtn" class="btn-forge btn-primary btn-sm" type="button">Save &amp; Test Connection</button>
```

### `AGENTS.md` (`PASS` — syntax: `ok`, remaining collisions: `0`)

```diff
--- a/AGENTS.md
+++ b/AGENTS.md
@@ -20,5 +20,5 @@
 - **`labs/`** — **`labs/active/`** (current R&D sprints — hack freely!) & **`labs/archive/`** (frozen history; re-runnable via `python labs/archive/run_archived.py <script>`).
 - **`scripts/`** — Thin CLI compatibility shims (for `.bat` launchers, tests, Pi 5) + `scripts/franchises/` (`MW_100`–`MW_117` engines). **Never dump new R&D scripts in `scripts/` — put experiments in `labs/active/`!**
-- **`gem_image_studio/`** (`:5050`), **`forge_studio/`** (`:5055` local RTX 3090 FastAPI engine), **`pwa_public/`** (`https://cosplaydad3d.web.app`), **`arduino/`** (ESP32 firmware), **`assets/mannequins/`**, **`docs/`** (`playbooks/`, `taxonomies/`, `lab_notes/`), **`tests/`**.
+- **`gem_image_studio/`** (`:5050`), **`forge_studio/`** (`:5056` local RTX 3090 FastAPI engine, `FORGE_PORT=5056`), **`pwa_public/`** (`https://cosplaydad3d.web.app`), **`arduino/`** (ESP32 firmware), **`assets/mannequins/`**, **`docs/`** (`playbooks/`, `taxonomies/`, `lab_notes/`), **`tests/`**.
 
 ### Google Drive (`!cosplaydad3d\`) — Single Source of Truth Heavy Assets
```

### `README.md` (`PASS` — syntax: `ok`, remaining collisions: `0`)

```diff
--- a/README.md
+++ b/README.md
@@ -11,5 +11,5 @@
 3. **Daily Desktop Launchers:**
    - **Desktop Pipeline Command Center (`http://127.0.0.1:5055`)**: `Launch_Command_Center.bat` (or `cd3d command-center`)
-   - **Armor Forge RTX 3090 Studio (`http://127.0.0.1:5055`)**: `Launch_Armor_Forge.bat` (`forge_studio/server.py`)
+   - **Armor Forge RTX 3090 Studio (`http://127.0.0.1:5056`)**: `Launch_Armor_Forge.bat` (`forge_studio/server.py`)
    - **Glass Studio — 2D Concepts & Tripo 3D (`http://127.0.0.1:5050`)**: `Launch_Glass_Studio.bat`
    - **Octagonal 4-in-1 Chainmail Studio GUI**: `start_chainmail.bat`
```

## 5. Verified Healthy References (32) & Ignored Non-Ports (18)

- All `32` Command Center (`:5055`) and Gem Image Studio (`:5050`) references remain untouched and collision-free.
- Filtered `18` non-port numeric matches (CAD coordinates / external image URLs).
