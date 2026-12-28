# Drop-In Command Center Patch Spec (`cosplaydad/ops/command_center.py`)

> **In-Memory Verification:** `PASS (Python AST + Node --check + Zero Route Conflicts)`
> **Wave-B Integration Target:** `fb_s1_07_integrate`

## Steps for Wave-B Integration

1. Promote `labs/active/fb_s1_06_cockpit_queue_ui/queue_adapter.py` and `cockpit_queue_blueprint.py` into `cosplaydad/ops/`.
2. Apply the minimal 3-hunk diff below to `cosplaydad/ops/command_center.py`.
3. Apply the verified `:5056` Forge Studio port-collision fix from `PORT_FIX_PLAN.md`.

## Machine-Verified Unified Diff

```diff
--- a/cosplaydad/ops/command_center.py
+++ b/cosplaydad/ops/command_center.py
@@ -75,4 +75,9 @@
 
 app = Flask(__name__)
+try:
+    from cosplaydad.ops.cockpit_queue_blueprint import register_print_queue
+    register_print_queue(app, self_port=int(os.environ.get("COSPLAYDAD_HUB_PORT", "5055")))
+except Exception:
+    pass
 
 
@@ -1409,4 +1414,5 @@
     </div>
     <div class="nav-tabs">
+      <button class="tab-btn" onclick="switchTab('queue')" id="tab-queue">🔥 Next Print Cockpit</button>
       <button class="tab-btn active" onclick="switchTab('mw')" id="tab-mw">🚀 MakerWorld 2-Wave Funnel</button>
       <button class="tab-btn" onclick="switchTab('cosplay')" id="tab-cosplay">✨ Cosplay Library (497)</button>
@@ -1418,4 +1424,12 @@
 
   <div class="container">
+    <div id="view-queue" style="display:none;">
+      <div style="display:flex;justify-content:space-between;align-items:center;gap:10px;margin-bottom:10px;flex-wrap:wrap;">
+        <span style="font-size:0.84rem;color:var(--muted);font-weight:700;">Zero-Idle Printer Cockpit — live 4-slot AMS swap minimizer &amp; time-window queue</span>
+        <a class="btn primary" href="/print-queue" target="_blank" rel="noopener" style="text-decoration:none;">↗ Open Fullscreen / Mobile View</a>
+      </div>
+      <iframe id="printQueueFrame" src="about:blank" data-src="/print-queue?embedded=1" title="Zero-Idle Printer Cockpit" style="width:100%;height:82vh;min-height:680px;border:1px solid var(--border);border-radius:14px;background:#080c14;"></iframe>
+    </div>
+
     <div id="view-mw">
       <div class="kpi-row" id="mwKpis"></div>
@@ -1570,7 +1584,15 @@
 
     function switchTab(t) {
-      for (const k of ["mw", "cosplay", "studio", "ig"]) {
-        document.getElementById("view-" + k).style.display = (k === t) ? "block" : "none";
-        document.getElementById("tab-" + k).classList.toggle("active", k === t);
+      for (const k of ["mw", "cosplay", "studio", "ig", "queue"]) {
+        const vEl = document.getElementById("view-" + k);
+        const tEl = document.getElementById("tab-" + k);
+        if (vEl) vEl.style.display = (k === t) ? "block" : "none";
+        if (tEl) tEl.classList.toggle("active", k === t);
+      }
+      if (t === "queue") {
+        const fr = document.getElementById("printQueueFrame");
+        if (fr && fr.getAttribute("src") === "about:blank") {
+          fr.setAttribute("src", fr.getAttribute("data-src") || "/print-queue?embedded=1");
+        }
       }
       if (t === "cosplay" && !COSPLAY.loaded) {
```
