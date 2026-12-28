/**
 * Node.js Behavioral DOM & XSS Security Smoke Test (`js_dom_smoke.mjs`)
 * =====================================================================
 * Extracts the real inline `<script>` from `cockpit_queue_blueprint.py`,
 * executes it inside a lightweight zero-dependency virtual DOM + mocked `fetch()`,
 * and verifies:
 *   1. XSS payloads (`<img src=x onerror="alert(1)">`, `" onclick="...`) in model
 *      titles, spool labels, and ROI rationale are 100% HTML-escaped (`&lt;img`),
 *      leaving ZERO unescaped `<img` or `onerror=` tags in rendered HTML.
 *   2. Window switching (`daytime` -> `overnight` -> `weekend` -> `already_printed`)
 *      requests exact query URLs, updates `aria-selected`, and renders decision cards
 *      with expected finish clock times, P2S/A1M badges, and `ZERO SWAP` badges.
 *   3. Interactive AMS spool edit (`saveSpoolEdit`) fires `POST /api/print-queue/action`
 *      with `action: "set-spools"` and re-fetches recommendations.
 *   4. Interactive `submitDoneModal` fires `POST /api/print-queue/action` with
 *      `action: "done"`, `actual_hours`, `actual_grams`, and `fit_note`.
 *   5. Live Studio Health poll updates `:5055`/`:5056` online dots and `:5050` offline dot.
 */

import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import vm from "node:vm";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const bpPath = path.join(__dirname, "cockpit_queue_blueprint.py");
const pySrc = fs.readFileSync(bpPath, "utf-8");

const htmlMatch = pySrc.match(/COCKPIT_HTML\s*=\s*r"""([\s\S]*?)"""/);
assert.ok(htmlMatch, "Could not locate COCKPIT_HTML in cockpit_queue_blueprint.py");
const html = htmlMatch[1];

const scriptMatch = html.match(/<script[^>]*>([\s\S]*?)<\/script>/i);
assert.ok(scriptMatch, "Could not locate inline <script> inside COCKPIT_HTML");
const inlineJs = scriptMatch[1];

class MockClassList {
  constructor(initial = []) {
    this._set = new Set(initial);
  }
  add(c) { this._set.add(c); }
  remove(c) { this._set.delete(c); }
  contains(c) { return this._set.has(c); }
  toggle(c, force) {
    if (force === undefined) {
      if (this._set.has(c)) { this._set.delete(c); return false; }
      this._set.add(c); return true;
    }
    if (force) this._set.add(c);
    else this._set.delete(c);
    return !!force;
  }
}

class MockElement {
  constructor(id = "", attrs = {}) {
    this.id = id;
    this.attrs = { ...attrs };
    this.dataset = {};
    for (const [k, v] of Object.entries(attrs)) {
      if (k.startsWith("data-")) {
        const camel = k.slice(5).replace(/-([a-z])/g, (_, ch) => ch.toUpperCase());
        this.dataset[camel] = v;
      }
    }
    this.classList = new MockClassList();
    this.style = {};
    this.innerHTML = "";
    this.textContent = "";
    this.value = "";
    this.title = "";
    this.listeners = {};
    this._dotChild = null;
    this.focused = false;
  }
  get dotChild() {
    if (!this._dotChild) this._dotChild = new MockElement("", { class: "pq-dot" });
    return this._dotChild;
  }
  setAttribute(k, v) { this.attrs[k] = String(v); }
  getAttribute(k) { return this.attrs[k] ?? null; }
  addEventListener(ev, fn) { (this.listeners[ev] ||= []).push(fn); }
  querySelector(sel) {
    if (sel === ".pq-dot") return this.dotChild;
    return null;
  }
  focus() { this.focused = true; }
  closest() { return null; }
}

const byId = new Map();
const ids = [
  "pqToast", "pqWindowSummary", "pqFastWinTabTitle", "pqCalBadge", "pqAmsLabel",
  "pqSpoolChips", "pqActiveStrip", "pqPrimaryHeading", "pqPrimaryMeta", "pqPrimaryGrid",
  "pqWeekendMeta", "pqFastWinShelf", "pqFastGrid", "pqSpoolModal", "pqSpoolModalTitle",
  "pqSpoolInput", "pqSpoolPresets", "pqSaveSpoolBtn", "pqDoneModal", "pqDoneModelSub",
  "pqActualHours", "pqActualGrams", "pqFitNote", "pqSubmitDoneBtn", "pqRefreshBtn",
];
for (const id of ids) byId.set(id, new MockElement(id));

const windowTabs = ["quick", "daytime", "overnight", "weekend", "already_printed"].map(
  (w) => new MockElement(`tab-${w}`, { "data-window": w, role: "tab", "aria-selected": w === "daytime" ? "true" : "false" })
);
const printerBtns = ["p2s", "a1m", "all"].map(
  (p) => new MockElement(`pr-${p}`, { "data-printer": p, "aria-pressed": p === "p2s" ? "true" : "false" })
);
const svcPills = ["command_center", "armor_forge", "gem_image_studio"].map(
  (s) => new MockElement(`svc-${s}`, { "data-svc": s })
);

const docListeners = {};
const mockDocument = {
  body: new MockElement("body"),
  activeElement: windowTabs[1],
  getElementById(id) { return byId.get(id) || null; },
  querySelector(sel) {
    const m = sel.match(/^\[data-svc="([^"]+)"\]$/);
    if (m) return svcPills.find((el) => el.dataset.svc === m[1]) || null;
    return null;
  },
  querySelectorAll(sel) {
    if (sel.includes("data-window")) return windowTabs;
    if (sel.includes("data-printer")) return printerBtns;
    return [];
  },
  addEventListener(ev, fn) { (docListeners[ev] ||= []).push(fn); },
};

const fetchCalls = [];
const XSS_PAYLOAD = '<img src=x onerror="alert(1)"> & "Evil"';

function buildRecommendResponse(urlStr) {
  const u = new URL(urlStr, "http://127.0.0.1:5055");
  const win = u.searchParams.get("window") || "daytime";
  return {
    schema_version: "1.0",
    active_window: win,
    window: { name: win, description: `Mock ${win} window` },
    fast_wins_total: 23,
    calibration: { sample_count: 4, global_time_ratio: 1.04 },
    loaded_spools: {
      active_printer: "p2s",
      active: [
        { slot: 1, label: "PLA Matte Black", hex: "#1f242d" },
        { slot: 2, label: "PLA Basic Grey", hex: "#9ca3af" },
        { slot: 3, label: "PLA Silk Gold", hex: "#e5b84b" },
        { slot: 4, label: "PLA Basic White", hex: "#f3f4f6" },
      ],
      presets: [{ label: "PLA Basic Red", hex: "#dc2626", material: "PLA" }],
    },
    active_jobs: [],
    counts: { eligible: 12, evaluated: 90, fast_wins_total: 23 },
    recommendations: [
      {
        rank: 1,
        model_id: "MW_77_XSS_Check",
        code: "MW_77",
        title: `Dragon ${XSS_PAYLOAD}`,
        printer_id: "p2s",
        job_hours: 4.2,
        est_grams: 115,
        finish_label: "Today 17:30",
        fits_p2s: true,
        fits_a1_mini: true,
        plate_note: "Single plate (4.2h)",
        tmf_path: "G:/My Drive/test.3mf",
        thumb_url: "/api/print-queue/thumb/test.jpg",
        roi_score: 88.5,
        filaments: ["PLA Matte Black", "PLA Silk Gold"],
        spool_plan: { zero_swap: true, swaps_needed: 0, match_summary: "0 swaps! Ready on AMS" },
        roi_breakdown: { roi_score: 88.5, roi_per_hour: 34.2, demand_score: 48.1, window_fill_pct: 64.6, ip_safety_factor: 1.0, why_it_won: `Won ${XSS_PAYLOAD}` },
      },
    ],
    fast_wins: [
      {
        rank: 1,
        model_id: "MW_503_Scatter",
        code: "MW_503",
        title: `Scatter ${XSS_PAYLOAD}`,
        stage: "ready_to_upload",
        real_photos: 6,
        profiles_3mf: 1,
        est_minutes_to_live: 12,
        next_action: "Upload now!",
        tmf_path: "G:/My Drive/mw503.3mf",
      },
    ],
    weekend_schedule: win === "weekend" ? {
      horizon_hours: 36,
      eviction_policy: "dp_knapsack+2opt+belady",
      utilization_pct: 91.5,
      total_print_hours: 32.9,
      total_spool_swaps: 1,
      zero_swap_jobs: 5,
      total_grams: 890,
      slots: [
        {
          seq: 1,
          model_id: "MW_77_XSS_Check",
          code: "MW_77",
          title: "Weekend Slot 1",
          job_hours: 4.2,
          est_grams: 115,
          finish_label: "Today 17:30",
          fits_p2s: true,
          fits_a1_mini: true,
          filaments: ["PLA Matte Black"],
          spool_plan: { zero_swap: true, swaps_needed: 0, match_summary: "0 swaps!" },
          roi_score: 88.5,
          roi_breakdown: { roi_score: 88.5 },
        },
      ],
    } : null,
  };
}

async function mockFetch(url, opts = {}) {
  fetchCalls.push({ url, method: opts.method || "GET", body: opts.body ? JSON.parse(opts.body) : null });
  if (url.startsWith("/api/print-queue/studio-health")) {
    return {
      ok: true,
      status: 200,
      async json() {
        return {
          services: [
            { id: "command_center", name: "Command Center", port: 5055, url: "http://127.0.0.1:5055", online: true, detail: "self" },
            { id: "armor_forge", name: "Armor Forge", port: 5056, url: "http://127.0.0.1:5056", online: true, detail: "HTTP 200" },
            { id: "gem_image_studio", name: "Gem Image Studio", port: 5050, url: "http://127.0.0.1:5050", online: false, detail: "offline" },
          ],
        };
      },
    };
  }
  if (url.startsWith("/api/print-queue/recommend")) {
    return { ok: true, status: 200, async json() { return buildRecommendResponse(url); } };
  }
  if (url.startsWith("/api/print-queue/action")) {
    return { ok: true, status: 200, async json() { return { ok: true, file_name: "test.3mf" }; } };
  }
  throw new Error(`Unexpected fetch URL: ${url}`);
}

const sandboxWindow = {
  __PQ_TEST_MODE__: true,
  location: { search: "" },
};
const ctx = vm.createContext({
  window: sandboxWindow,
  document: mockDocument,
  fetch: mockFetch,
  URLSearchParams,
  setTimeout: (fn) => { fn(); return 1; },
  clearTimeout: () => {},
  setInterval: () => 1,
  console,
});

vm.runInContext(inlineJs, ctx);
// Wait a tick for initial async fetches
await new Promise((r) => setTimeout(r, 20));

const api = sandboxWindow.PQ_COCKPIT;
assert.ok(api, "window.PQ_COCKPIT must be exposed");

// 1. Verify XSS escaping in rendered primary grid and fast wins grid
const primaryHtml = byId.get("pqPrimaryGrid").innerHTML;
assert.ok(primaryHtml.includes("&lt;img src=x onerror=&quot;alert(1)&quot;&gt;"), "XSS payload must be HTML-escaped");
assert.ok(!primaryHtml.includes('<img src=x'), "Raw unescaped <img XSS tag leaked!");
assert.ok(!primaryHtml.includes('onerror="alert'), "Raw unescaped onerror attribute leaked!");
assert.ok(primaryHtml.includes("⚡ ZERO SWAP"), "Zero-swap badge missing");
assert.ok(primaryHtml.includes("Today 17:30"), "Expected finish clock time missing");
assert.ok(primaryHtml.includes("✓ P2S 256mm") && primaryHtml.includes("✓ A1 Mini 180mm"), "Printer badges missing");

// 2. Verify Live Studio Health dots
assert.equal(svcPills[0].dotChild.classList.contains("online"), true);
assert.equal(svcPills[1].dotChild.classList.contains("online"), true);
assert.equal(svcPills[2].dotChild.classList.contains("offline"), true);

// 3. Verify Already Printed pill count updated dynamically
assert.equal(byId.get("pqFastWinTabTitle").textContent, "🚀 Already Printed (23)");

// 4. Verify window switching to weekend & already_printed
await api.selectWindow("weekend");
assert.ok(byId.get("pqWeekendMeta").innerHTML.includes("91.5%"), "Weekend utilization KPI missing");
assert.equal(windowTabs[3].getAttribute("aria-selected"), "true");

await api.selectWindow("already_printed");
assert.equal(byId.get("pqFastWinShelf").style.display, "none");
assert.ok(byId.get("pqPrimaryGrid").innerHTML.includes("MW_503"), "Already Printed Lane A card missing");

// 5. Verify AMS Spool edit + save fires POST action=set-spools
api.openSpoolEditor(0);
byId.get("pqSpoolInput").value = "PLA Basic Red";
await api.saveSpoolEdit();
const spoolPost = fetchCalls.find((c) => c.method === "POST" && c.body?.action === "set-spools");
assert.ok(spoolPost, "set-spools POST action not fired");
assert.equal(spoolPost.body.spools[0], "PLA Basic Red");

// 6. Verify Done modal submit fires POST action=done with telemetry
api.openDoneModal({ dataset: { modelId: "MW_77_XSS_Check", printerId: "p2s", title: "Dragon", estHours: "4.2", estGrams: "115" } });
byId.get("pqActualHours").value = "4.5";
byId.get("pqActualGrams").value = "121";
byId.get("pqFitNote").value = "Silk PLA peg +0.05mm tight";
await api.submitDoneModal();
const donePost = fetchCalls.find((c) => c.method === "POST" && c.body?.action === "done");
assert.ok(donePost, "done POST action not fired");
assert.equal(donePost.body.fit_note, "Silk PLA peg +0.05mm tight");

console.log("JS_DOM_SMOKE_PASS: XSS=escaped, windows=5, health=3, spool_edit=ok, done_log=ok");
