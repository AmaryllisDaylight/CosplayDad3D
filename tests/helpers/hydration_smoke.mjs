#!/usr/bin/env node
/**
 * Real Client-Side JS Hydration Smoke Harness (`hydration_smoke.mjs`)
 * ===================================================================
 * Loads the compiled SSR HTML files from `preview_pwa/`, executes the REAL
 * unmodified `pwa_public/model.js` and `pwa_public/app.js` inside a Node.js `vm`
 * sandbox with a real HTML-parsing DOM shim, and asserts:
 *   1. Zero uncaught runtime errors during bootstrap & hydration.
 *   2. Zero duplicated DOM nodes after JS hydrates on top of SSR HTML.
 *   3. Full client-side interactivity (gallery stepping, profile selection,
 *      tab switching, AMS filter pills, sizing calculator).
 */

import fs from "node:fs";
import path from "node:path";
import vm from "node:vm";

const VOID_TAGS = new Set([
  "area", "base", "br", "col", "embed", "hr", "img", "input",
  "link", "meta", "param", "source", "track", "wbr",
]);

function decodeEntities(str) {
  return String(str || "")
    .replace(/&amp;/g, "&")
    .replace(/&lt;/g, "<")
    .replace(/&gt;/g, ">")
    .replace(/&quot;/g, '"')
    .replace(/&#x27;|&#39;/g, "'");
}

class ClassList {
  constructor(el) {
    this.el = el;
  }
  _set() {
    const raw = this.el.attrs.get("class") || "";
    return new Set(raw.split(/\s+/).filter(Boolean));
  }
  _save(s) {
    this.el.attrs.set("class", Array.from(s).join(" "));
  }
  add(...names) {
    const s = this._set();
    for (const n of names) if (n) s.add(n);
    this._save(s);
  }
  remove(...names) {
    const s = this._set();
    for (const n of names) s.delete(n);
    this._save(s);
  }
  toggle(name, force) {
    const s = this._set();
    const shouldAdd = force !== undefined ? Boolean(force) : !s.has(name);
    if (shouldAdd) s.add(name);
    else s.delete(name);
    this._save(s);
    return shouldAdd;
  }
  contains(name) {
    return this._set().has(name);
  }
}

class MiniElement {
  constructor(tag, attrs = {}) {
    this.nodeType = 1;
    this.tagName = tag.toUpperCase();
    this.tag = tag.toLowerCase();
    this.attrs = new Map();
    for (const [k, v] of Object.entries(attrs)) {
      this.attrs.set(k.toLowerCase(), String(v));
    }
    this.children = [];
    this._text = "";
    this.style = {};
    this.listeners = new Map();
    this.classList = new ClassList(this);
    this.onclick = null;
    this.value = this.attrs.get("value") || "";
    this.disabled = false;
  }
  get id() {
    return this.attrs.get("id") || "";
  }
  set id(v) {
    this.attrs.set("id", String(v));
  }
  get className() {
    return this.attrs.get("class") || "";
  }
  set className(v) {
    this.attrs.set("class", String(v));
  }
  get href() {
    return this.attrs.get("href") || "";
  }
  set href(v) {
    this.attrs.set("href", String(v));
  }
  get src() {
    return this.attrs.get("src") || "";
  }
  set src(v) {
    this.attrs.set("src", String(v));
  }
  getAttribute(name) {
    const key = String(name).toLowerCase();
    return this.attrs.has(key) ? this.attrs.get(key) : null;
  }
  setAttribute(name, val) {
    this.attrs.set(String(name).toLowerCase(), String(val));
  }
  addEventListener(ev, fn) {
    if (!this.listeners.has(ev)) this.listeners.set(ev, []);
    this.listeners.get(ev).push(fn);
  }
  scrollIntoView() {}
  reset() {}
  get textContent() {
    if (!this.children.length) return this._text;
    return this._text + this.children.map((c) => c.textContent).join("");
  }
  set textContent(v) {
    this.children = [];
    this._text = String(v ?? "");
  }
  get innerHTML() {
    return this._rawHtml !== undefined ? this._rawHtml : this.textContent;
  }
  set innerHTML(htmlStr) {
    this._rawHtml = String(htmlStr ?? "");
    const parsed = parseHtmlFragment(this._rawHtml);
    this.children = parsed.children;
    this._text = parsed._text;
  }
  walk(fn) {
    fn(this);
    for (const ch of this.children) ch.walk(fn);
  }
  querySelectorAll(selector) {
    const parts = selector.trim().split(/\s+/);
    const matchSingle = (el, sel) => {
      if (sel.startsWith("#")) return el.id === sel.slice(1);
      if (sel.startsWith(".")) return el.classList.contains(sel.slice(1));
      const dotIdx = sel.indexOf(".");
      if (dotIdx > 0) {
        return el.tag === sel.slice(0, dotIdx).toLowerCase() && el.classList.contains(sel.slice(dotIdx + 1));
      }
      return el.tag === sel.toLowerCase();
    };
    const results = [];
    if (parts.length === 1) {
      this.walk((el) => {
        if (el !== this && matchSingle(el, parts[0])) results.push(el);
      });
      return results;
    }
    // 2-level descendant selector e.g. `#mwFilterPills .mw-pill`
    const roots = this.querySelectorAll(parts[0]);
    for (const r of roots) {
      for (const hit of r.querySelectorAll(parts.slice(1).join(" "))) {
        if (!results.includes(hit)) results.push(hit);
      }
    }
    return results;
  }
}

function parseAttrs(attrStr) {
  const attrs = {};
  const re = /([a-zA-Z0-9_:-]+)(?:\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s>]+)))?/g;
  let m;
  while ((m = re.exec(attrStr)) !== null) {
    const k = m[1];
    const v = m[2] !== undefined ? m[2] : m[3] !== undefined ? m[3] : m[4] !== undefined ? m[4] : "";
    attrs[k] = decodeEntities(v);
  }
  return attrs;
}

function parseHtmlFragment(htmlStr) {
  const root = new MiniElement("root");
  const stack = [root];
  // Strip script/style blocks from DOM parsing (script inline IDs extracted separately)
  const cleaned = String(htmlStr || "")
    .replace(/<!--[\s\S]*?-->/g, "")
    .replace(/<script\b[^>]*>[\s\S]*?<\/script>/gi, "")
    .replace(/<style\b[^>]*>[\s\S]*?<\/style>/gi, "");

  const tokenRe = /<(\/?)([a-zA-Z][a-zA-Z0-9-]*)([^>]*?)(\/?)>|([^<]+)/g;
  let m;
  while ((m = tokenRe.exec(cleaned)) !== null) {
    if (m[5] !== undefined) {
      const txt = decodeEntities(m[5]);
      if (txt) stack[stack.length - 1]._text += txt;
      continue;
    }
    const isClose = m[1] === "/";
    const tag = m[2].toLowerCase();
    const attrStr = m[3] || "";
    const selfClose = m[4] === "/" || VOID_TAGS.has(tag);

    if (isClose) {
      for (let i = stack.length - 1; i >= 1; i--) {
        if (stack[i].tag === tag) {
          stack.length = i;
          break;
        }
      }
    } else {
      const el = new MiniElement(tag, parseAttrs(attrStr));
      // For <select>, pick selected <option> or first <option> lazily via parent
      stack[stack.length - 1].children.push(el);
      if (!selfClose) stack.push(el);
    }
  }
  // Hydrate <select> initial values from <option selected> or first <option>
  root.walk((el) => {
    if (el.tag === "select") {
      const opts = el.querySelectorAll("option");
      const sel = opts.find((o) => o.attrs.has("selected")) || opts[0];
      if (sel) el.value = sel.attrs.get("value") ?? sel.textContent.trim();
    }
  });
  return root;
}

function createSandbox(htmlStr, pathname, filesMap) {
  const root = parseHtmlFragment(htmlStr);
  const titleEl = root.querySelectorAll("title")[0];
  const docListeners = new Map();

  const document = {
    title: titleEl ? titleEl.textContent : "",
    getElementById(id) {
      let found = null;
      root.walk((el) => {
        if (!found && el.id === id) found = el;
      });
      return found;
    },
    querySelectorAll(sel) {
      return root.querySelectorAll(sel);
    },
    querySelector(sel) {
      return root.querySelectorAll(sel)[0] || null;
    },
    addEventListener(ev, fn) {
      if (!docListeners.has(ev)) docListeners.set(ev, []);
      docListeners.get(ev).push(fn);
    },
  };

  const storage = new Map();
  const localStorage = {
    getItem: (k) => (storage.has(k) ? storage.get(k) : null),
    setItem: (k, v) => storage.set(k, String(v)),
    removeItem: (k) => storage.delete(k),
  };

  const windowObj = {
    document,
    location: {
      origin: "https://cosplaydad3d.web.app",
      href: `https://cosplaydad3d.web.app${pathname}`,
      pathname,
      search: "",
    },
    history: {
      replaceState(_s, _t, u) {
        this._lastUrl = u;
      },
    },
    navigator: {},
    localStorage,
    addEventListener() {},
    scrollTo() {},
    setTimeout,
    clearTimeout,
    URL,
    URLSearchParams,
    console,
    encodeURIComponent,
    JSON,
    Math,
    Date,
    Set,
    Array,
    Object,
    String,
    Number,
    Boolean,
    RegExp,
    Error,
    Promise,
    parseInt,
    parseFloat,
    isNaN,
  };
  windowObj.window = windowObj;
  windowObj.self = windowObj;

  // Extract inline `window.CD3D_MODEL_ID = ...;` if present in compiled HTML
  const idMatch = htmlStr.match(/window\.CD3D_MODEL_ID\s*=\s*("[^"]+"|'[^']+')/);
  if (idMatch) {
    windowObj.CD3D_MODEL_ID = JSON.parse(idMatch[1].replace(/^'|'$/g, '"'));
  }

  windowObj.fetch = async (url) => {
    const u = String(url);
    if (filesMap[u]) {
      return {
        ok: true,
        json: async () => JSON.parse(filesMap[u]),
        text: async () => filesMap[u],
      };
    }
    if (u.includes("firestore.googleapis.com")) {
      return { ok: true, json: async () => ({ documents: [] }), text: async () => '{"documents":[]}' };
    }
    return { ok: false, status: 404, json: async () => ({}), text: async () => "" };
  };

  const ctx = vm.createContext(windowObj);
  return { ctx, document, windowObj };
}

function assert(cond, msg) {
  if (!cond) throw new Error(`HYDRATION ASSERT FAILED: ${msg}`);
}

async function flushMicrotasks() {
  for (let i = 0; i < 12; i++) {
    await new Promise((r) => setTimeout(r, 5));
  }
}

async function main() {
  const [srcDir, previewDir] = process.argv.slice(2);
  if (!srcDir || !previewDir) {
    console.error("Usage: node hydration_smoke.mjs <pwa_src> <preview_dir>");
    process.exit(2);
  }

  const modelsCatalogTxt = fs.readFileSync(path.join(srcDir, "models_catalog.json"), "utf8");
  const catalogTxt = fs.readFileSync(path.join(srcDir, "catalog.json"), "utf8");
  const modelJs = fs.readFileSync(path.join(srcDir, "model.js"), "utf8");
  const appJs = fs.readFileSync(path.join(srcDir, "app.js"), "utf8");
  const modelsCatalog = JSON.parse(modelsCatalogTxt);

  const filesMap = {
    "/models_catalog.json": modelsCatalogTxt,
    "/catalog.json": catalogTxt,
  };

  const summary = { models_hydrated: [], home_hydrated: false };

  // 1. Hydrate EVERY compiled direct model page with real `model.js`
  for (const m of modelsCatalog.models) {
    const slug = m.slug.replace(/^\/|\/$/g, "");
    const htmlPath = path.join(previewDir, slug, "index.html");
    const htmlStr = fs.readFileSync(htmlPath, "utf8");
    const { ctx, document, windowObj } = createSandbox(htmlStr, `/${slug}/`, filesMap);

    assert(windowObj.CD3D_MODEL_ID === m.id, `${slug}: CD3D_MODEL_ID mismatch`);
    vm.runInContext(modelJs, ctx, { filename: "model.js" });
    await flushMicrotasks();

    assert(document.getElementById("mModelTitle").textContent === m.title, `${slug}: title mismatch after hydrate`);
    const stageImgs = document.getElementById("mStageMedia").querySelectorAll("img");
    assert(stageImgs.length === 1, `${slug}: expected 1 stage img after hydrate, got ${stageImgs.length}`);
    const thumbBtns = document.getElementById("mThumbs").querySelectorAll(".m-thumb");
    assert(thumbBtns.length === m.gallery.length, `${slug}: expected ${m.gallery.length} thumbs, got ${thumbBtns.length}`);
    const profBtns = document.getElementById("mProfilesList").querySelectorAll(".m-prof-item");
    assert(profBtns.length === m.profiles.length, `${slug}: expected ${m.profiles.length} profile btns, got ${profBtns.length}`);
    const panelH2s = document.getElementById("mTabPanel").querySelectorAll("h2");
    assert(panelH2s.length === 1, `${slug}: expected 1 h2 in #mTabPanel, got ${panelH2s.length}`);

    // Exercise interactive controls
    windowObj.stepGallery(1);
    assert(document.getElementById("mCounter").textContent === `2 / ${m.gallery.length}`, `${slug}: stepGallery(1) failed`);
    windowObj.jumpGallery(0);
    windowObj.switchModelTab("profiles");
    assert(document.getElementById("mTabPanel").querySelectorAll(".m-prof-detail-card").length === m.profiles.length, `${slug}: profiles tab failed`);
    windowObj.switchModelTab("files");
    assert(document.getElementById("mTabPanel").querySelectorAll(".m-file-row").length >= m.profiles.length, `${slug}: files tab failed`);
    windowObj.switchModelTab("overview");
    if (m.profiles.length > 1) {
      const second = m.profiles[1];
      windowObj.selectProfile(second.id);
      assert(document.getElementById("mDlFilename").textContent === second.filename, `${slug}: selectProfile failed`);
    }
    summary.models_hydrated.push(slug);
  }

  // 2. Hydrate compiled homepage `index.html` with real `app.js`
  const homeHtml = fs.readFileSync(path.join(previewDir, "index.html"), "utf8");
  const { ctx: hCtx, document: hDoc, windowObj: hWin } = createSandbox(homeHtml, "/", filesMap);
  vm.runInContext(appJs, hCtx, { filename: "app.js" });
  await flushMicrotasks();

  const directCards = hDoc.getElementById("mwDirectGrid").querySelectorAll(".mw-card");
  assert(directCards.length === modelsCatalog.models.length, `home: expected ${modelsCatalog.models.length} .mw-card, got ${directCards.length}`);

  const extCards = hDoc.getElementById("mwExternalGrid").querySelectorAll(".mw-ext-card");
  assert(extCards.length === 12, `home: expected 12 .mw-ext-card, got ${extCards.length}`);

  const pdfCards = hDoc.getElementById("pdfGuidesGrid").querySelectorAll(".pdf-card");
  assert(pdfCards.length === 14, `home: expected 14 .pdf-card, got ${pdfCards.length}`);

  const seriesCards = hDoc.getElementById("seriesGrid").querySelectorAll(".series-card");
  assert(seriesCards.length === 6, `home: expected 6 .series-card, got ${seriesCards.length}`);

  // Exercise interactive filters, tabs & sizing calculator
  hWin.setDirectFilter("ams");
  const amsCards = hDoc.getElementById("mwDirectGrid").querySelectorAll(".mw-card");
  assert(amsCards.length === 2, `home: AMS filter expected 2 cards, got ${amsCards.length}`);
  hWin.setDirectFilter("all");
  assert(hDoc.getElementById("mwDirectGrid").querySelectorAll(".mw-card").length === modelsCatalog.models.length, "home: filter reset failed");

  hWin.switchTab("guides");
  assert(hDoc.getElementById("tabPanel-guides").style.display === "block", "home: switchTab('guides') failed");
  hWin.updateFitCalc(false);
  assert(hDoc.getElementById("calcOutputBox").textContent.includes("%"), "home: updateFitCalc failed");
  hWin.switchTab("models");

  summary.home_hydrated = true;
  console.log(JSON.stringify({ ok: true, ...summary }));
}

main().catch((err) => {
  console.error(err.stack || String(err));
  process.exit(1);
});
