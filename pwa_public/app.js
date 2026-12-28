const FIREBASE_CONFIG = {
  apiKey: "AIzaSyCJy9zQuErk9S0WNbqmVTnmGec_PHB1TbA",
  authDomain: "myairotica.firebaseapp.com",
  projectId: "myairotica",
  storageBucket: "myairotica.firebasestorage.app",
  messagingSenderId: "819713105740",
  appId: "1:819713105740:web:af9278673076f44fbef9e9",
};

const PROJECT_ID = FIREBASE_CONFIG.projectId;
const DOC_ROOT = `projects/${PROJECT_ID}/databases/(default)/documents`;
const DB_BASE = `https://firestore.googleapis.com/v1/${DOC_ROOT}`;
const COMMIT_URL = `https://firestore.googleapis.com/v1/${DOC_ROOT}:commit`;

let fbAuth = null;
let currentUser = null;
let pendingAuthAction = null;

try {
  if (window.firebase && !firebase.apps.length) {
    firebase.initializeApp(FIREBASE_CONFIG);
  }
  if (window.firebase && firebase.auth) {
    fbAuth = firebase.auth();
  }
} catch (err) {
  console.warn("Firebase Auth init warning:", err);
}

const SERIES_CARDS = [
  {
    badge: "3-KIT PROP ECOSYSTEM",
    title: "MW_60 Flinn's Lantern (Std, 19\" XL & Hook)",
    desc: "13.1\" handheld carry, 19\" Grand XL display, and slide-lock wall sconce with 1.64mm zero-grid diffusers & USB-C pass-through.",
    img: "/images/showcase_lantern_family.jpg",
    category: "Flinn's Lantern (MW_60)",
    modelHint: "MW_60 — Flinn's Lantern (13.1\" Standard Handheld)",
    finderQuery: "MW_60",
  },
  {
    badge: "WEARABLE COSPLAY ARMOR",
    title: "Forearm Bracers & Shoulder Pauldrons",
    desc: "Watertight 5mm+ anatomical shells, flared wrist cuffs, recessed 1-inch bracer strap slots, and 3-point pauldron footman bridges.",
    img: "/images/showcase_kraken_bracer.jpg",
    category: "Armor Sizing & Straps",
    modelHint: "MW_46 — Kraken Octopus Tentacle Bracer",
    finderQuery: "Bracer",
  },
  {
    badge: "ILLUMINATED PROPS",
    title: "EmberCore 3-Layer LED Armor & Relics",
    desc: "Millimeter-matched outer openwork shell + 0.8mm snap diffuser + 10mm optical air-gap backplate synced via ESP-NOW.",
    img: "/images/showcase_grenade_glow.jpg",
    category: "EmberCore LED Armor",
    modelHint: "MW_35 — EmberCore Holy Hand Grenade",
    finderQuery: "EmberCore",
  },
  {
    badge: "MASKS, PROPS & DECOR",
    title: "Cosplay Masks, Wig Clasps & Book Dragons",
    desc: "Adult-contoured cosplay masks (Dottore, Dainsleif, Xiao) with wig-safe clasp rigs plus support-clean shelf perchers & book dragons.",
    img: "/images/showcase_elven_bracer.jpg",
    category: "Masks, Props & Decor",
    modelHint: "MW_62 — Dottore Mask",
    finderQuery: "Mask",
  },
  {
    badge: "STUDIO HARDWARE",
    title: "EmberStage Pi 5 + OAK-D Photo Rig",
    desc: "3D-printed SK6812 RGBNW softboxes, weighted barn-door rim towers, Pi 5 7\" console, and Sparkle Motion Mini #6160 DMA code.",
    img: "/images/showcase_emberstage_rig.jpg",
    category: "EmberStage Studio Rig",
    modelHint: "EMBERSTAGE — EmberStage Pi 5 + OAK-D + SK6812 Automated Studio Rig",
    finderQuery: "EMBERSTAGE",
  },
  {
    badge: "PARAMETRIC & OPENSCAD",
    title: "Tabletop Bases, Mini Books & Hype Chains",
    desc: "Customizable miniature bases, snap-fit converters, movement trays, mini book keychains, 4-in-1 chainmail & AMS team chains.",
    img: "/images/showcase_tabletop_plinths.jpg",
    category: "Tabletop & OpenSCAD",
    modelHint: "TABLETOP 01 — Universal Miniature Bases Generator (15–170mm)",
    finderQuery: "TABLETOP",
  },
];

const GUIDE_MEDIA_MAP = {
  kb_mw60_flinns_lantern_guide: [
    "/images/showcase_lantern_family.jpg",
    "/images/showcase_lantern_xray.jpg",
  ],
  kb_bracer_pauldron_sizing_straps: [
    "/images/showcase_kraken_bracer.jpg",
    "/images/showcase_elven_bracer.jpg",
  ],
  kb_embercore_3layer_led_guide: [
    "/images/showcase_grenade_glow.jpg",
    "/images/showcase_elven_bracer.jpg",
  ],
  kb_emberstage_studio_rig_overview: [
    "/images/showcase_emberstage_rig.jpg",
  ],
  kb_openscad_parametric_suites: [
    "/images/showcase_tabletop_plinths.jpg",
    "/images/showcase_hype_chains.jpg",
  ],
};

const CATEGORIES = [
  ["all", "All Topics"],
  ["solved_only", "✅ Solved Guides"],
  ["open_only", "⏳ Open Questions"],
  ["mine_only", "👤 My Questions"],
  ["Flinn's Lantern (MW_60)", "🏮 Flinn's Lantern"],
  ["Armor Sizing & Straps", "🛡️ Armor & Straps"],
  ["EmberCore LED Armor", "🔥 EmberCore LED"],
  ["Masks, Props & Decor", "🎭 Masks & Decor"],
  ["EmberStage Studio Rig", "💡 EmberStage Rig"],
  ["Tabletop & OpenSCAD", "🎲 Tabletop & OpenSCAD"],
  ["Custom & Slicer Help", "⚙️ Slicer Help"],
];

const REQUEST_TYPES = [
  ["all", "All Requests"],
  ["Wearable Armor", "🛡️ Wearable Armor"],
  ["LED Prop & Weapon", "🏮 LED Props & Weapons"],
  ["Mask & Helmet", "🎭 Masks & Helmets"],
  ["Tabletop & OpenSCAD", "🎲 Tabletop & OpenSCAD"],
  ["Shelf Decor & Creature", "🐉 Shelf Dragons & Decor"],
];

const THREAD_LIST_MASK = [
  "title", "body", "category", "model_ref", "model_code",
  "author_name", "author_uid", "status", "pinned",
  "has_official_reply", "has_image", "reply_count",
  "created_at", "updated_at",
].map((f) => `mask.fieldPaths=${encodeURIComponent(f)}`).join("&");

const REQ_LIST_MASK = [
  "title", "body", "request_type", "author_name", "author_uid",
  "status", "vote_count", "official_note", "makerworld_url",
  "has_image", "created_at", "updated_at",
].map((f) => `mask.fieldPaths=${encodeURIComponent(f)}`).join("&");

let CATALOG = { guides: [], models: [] };
let DIRECT_MODELS = [];
let THREADS = [];
let REQUESTS = [];
let MY_VOTED_REQ_IDS = new Set();

let activeTab = "models";
let activeDirectFilter = "all";
let mwExternalLimit = 12;
let activeCat = "all";
let activeReqType = "all";

let stagedAskImage = "";
let stagedReplyImage = "";
let stagedReqImage = "";
let deferredInstallPrompt = null;

/* ==================== PWA INSTALL & SERVICE WORKER ==================== */
window.addEventListener("beforeinstallprompt", (e) => {
  e.preventDefault();
  deferredInstallPrompt = e;
  const btn = document.getElementById("installBtn");
  if (btn) {
    btn.style.display = "inline-flex";
    btn.onclick = async () => {
      deferredInstallPrompt.prompt();
      await deferredInstallPrompt.userChoice;
      btn.style.display = "none";
    };
  }
});

if ("serviceWorker" in navigator) {
  navigator.serviceWorker.register("/sw.js").catch(() => {});
}

/* ==================== AUTHENTICATION (GOOGLE + EMAIL) ==================== */
if (fbAuth) {
  fbAuth.onAuthStateChanged(async (user) => {
    currentUser = user || null;
    updateAuthUi();
    if (currentUser) {
      const display = currentUser.displayName || (currentUser.email ? currentUser.email.split("@")[0] : "");
      if (display && !localStorage.getItem("cd3d_author_name")) {
        localStorage.setItem("cd3d_author_name", display.replace(/cosplaydad/gi, "Builder"));
      }
      await syncUserVotes();
      if (typeof pendingAuthAction === "function") {
        const fn = pendingAuthAction;
        pendingAuthAction = null;
        closeAuthModal();
        fn();
      }
    } else {
      MY_VOTED_REQ_IDS.clear();
    }
    renderThreads();
    renderRequests();
  });
}

function updateAuthUi() {
  const btn = document.getElementById("authStatusBtn");
  const outPane = document.getElementById("authSignedOutPane");
  const inPane = document.getElementById("authSignedInPane");
  const accLabel = document.getElementById("authAccountLabel");

  if (currentUser) {
    const shortName = currentUser.displayName || (currentUser.email ? currentUser.email.split("@")[0] : "Builder");
    btn.className = "user-pill";
    btn.textContent = `👤 ${shortName.slice(0, 18)}`;
    outPane.style.display = "none";
    inPane.style.display = "flex";
    accLabel.textContent = currentUser.email || shortName;
  } else {
    btn.className = "btn btn-sm";
    btn.textContent = "🔐 Sign In";
    outPane.style.display = "flex";
    inPane.style.display = "none";
  }
}

function openAuthModal(reasonText = "", afterLoginFn = null) {
  pendingAuthAction = afterLoginFn || null;
  const errBox = document.getElementById("authErrorBox");
  errBox.style.display = "none";
  const reasonEl = document.getElementById("authModalReason");
  reasonEl.textContent = reasonText || "Sign in to submit model requests, upvote community ideas, and track your posts across devices.";
  document.getElementById("authModal").classList.add("open");
}

function closeAuthModal() {
  document.getElementById("authModal").classList.remove("open");
}

function showAuthError(msg) {
  const errBox = document.getElementById("authErrorBox");
  errBox.textContent = msg;
  errBox.style.display = "block";
}

async function signInWithGoogle() {
  if (!fbAuth) return showAuthError("Authentication service unavailable right now.");
  try {
    const provider = new firebase.auth.GoogleAuthProvider();
    await fbAuth.signInWithPopup(provider);
    showToast("Signed in!");
    if (!pendingAuthAction) closeAuthModal();
  } catch (err) {
    if (err && (err.code === "auth/popup-blocked" || err.code === "auth/operation-not-supported-in-this-environment")) {
      showAuthError("Popup blocked by this in-app browser — use Email & Password right below or open in Safari/Chrome.");
    } else if (err && err.code !== "auth/popup-closed-by-user") {
      showAuthError(err.message || "Google sign-in failed.");
    }
  }
}

async function signInOrCreateEmail(event) {
  event.preventDefault();
  if (!fbAuth) return showAuthError("Authentication service unavailable right now.");
  const email = document.getElementById("authEmail").value.trim();
  const pass = document.getElementById("authPass").value;
  const mode = window._authEmailMode || "signin";
  try {
    if (mode === "signup") {
      await fbAuth.createUserWithEmailAndPassword(email, pass);
      showToast("Account created & signed in!");
    } else {
      await fbAuth.signInWithEmailAndPassword(email, pass);
      showToast("Signed in!");
    }
    if (!pendingAuthAction) closeAuthModal();
  } catch (err) {
    showAuthError(err.message || "Could not sign in with email.");
  }
}

async function signOutUser() {
  if (fbAuth) await fbAuth.signOut();
  closeAuthModal();
  showToast("Signed out.");
}

async function getAuthHeaders() {
  const headers = { "Content-Type": "application/json" };
  if (currentUser) {
    try {
      const token = await currentUser.getIdToken();
      headers["Authorization"] = `Bearer ${token}`;
    } catch (_) {}
  }
  return headers;
}

/* ==================== UTILITIES & SAFE CLICKABLE MARKDOWN ==================== */
function showToast(msg) {
  const t = document.getElementById("toast");
  t.textContent = msg;
  t.style.display = "block";
  clearTimeout(window._toastTimer);
  window._toastTimer = setTimeout(() => { t.style.display = "none"; }, 3000);
}

function escapeHtml(str) {
  return String(str || "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function _buildSafeAnchor(rawUrl, labelText) {
  const cleanUrl = rawUrl.replace(/&amp;/g, "&").trim();
  if (!/^(https?:\/\/|\/|\?)/i.test(cleanUrl)) {
    return labelText;
  }
  const safeHref = escapeHtml(cleanUrl);
  const isInternalSpa = cleanUrl.startsWith("/?") || cleanUrl.startsWith("?");
  if (isInternalSpa) {
    return `<a href="${safeHref}" onclick="return handleInternalLink(event, '${safeHref}')">${labelText}</a>`;
  }
  return `<a href="${safeHref}" target="_blank" rel="noopener">${labelText}</a>`;
}

function formatRichText(raw) {
  const tokens = [];
  const stash = (html) => {
    const key = `@@TOK_${tokens.length}@@`;
    tokens.push(html);
    return key;
  };

  let s = escapeHtml(raw);

  // 1. Fenced code blocks ```lang\n...\n```
  s = s.replace(/```(?:[a-zA-Z0-9_+-]+)?\n([\s\S]*?)```/g, (_, code) =>
    stash(`<pre><code>${code.trimEnd()}</code></pre>`)
  );

  // 2. Inline code `...`
  s = s.replace(/`([^`\n]+)`/g, (_, code) => stash(`<code>${code}</code>`));

  // 3. Markdown links [label](url)
  s = s.replace(/\[([^\]\n]+)\]\(((?:https?:\/\/|\/|\?)[^\s)]+)\)/g, (_, label, url) =>
    stash(_buildSafeAnchor(url, label))
  );

  // 4. Bare https:// URLs or /files/guides/... PDF paths
  s = s.replace(/(^|[\s(])((?:https?:\/\/|\/files\/guides\/)[^\s<)]+)/g, (_, pre, url) => {
    let clean = url;
    let trail = "";
    while (/[.,;:!?]$/.test(clean)) {
      trail = clean.slice(-1) + trail;
      clean = clean.slice(0, -1);
    }
    return `${pre}${stash(_buildSafeAnchor(clean, escapeHtml(clean.replace(/&amp;/g, "&"))))}${trail}`;
  });

  // 5. Bold **text**
  s = s.replace(/\*\*([^*\n]+)\*\*/g, "<b>$1</b>");

  // 6. Line breaks
  s = s.replace(/\n/g, "<br/>");

  // Restore stashed HTML tokens
  tokens.forEach((html, idx) => {
    s = s.replace(`@@TOK_${idx}@@`, () => html);
  });
  return s;
}

function copyShareLink(relPath) {
  const full = new URL(relPath, window.location.origin).toString();
  if (navigator.clipboard && navigator.clipboard.writeText) {
    navigator.clipboard.writeText(full).then(() => showToast("🔗 Direct link copied to clipboard!"));
  } else {
    prompt("Copy link:", full);
  }
}

function openLightbox(src) {
  if (!src) return;
  document.getElementById("lightboxImg").src = src;
  document.getElementById("lightbox").classList.add("open");
}

function closeLightbox() {
  document.getElementById("lightbox").classList.remove("open");
}

function toFsVal(val) {
  if (typeof val === "boolean") return { booleanValue: val };
  if (typeof val === "number" && Number.isInteger(val)) return { integerValue: String(val) };
  if (typeof val === "number") return { doubleValue: val };
  return { stringValue: String(val ?? "") };
}

function fromFsDoc(doc) {
  const parts = (doc.name || "").split("/");
  const out = { id: parts[parts.length - 1] };
  const fields = doc.fields || {};
  for (const [k, v] of Object.entries(fields)) {
    if ("stringValue" in v) out[k] = v.stringValue;
    else if ("booleanValue" in v) out[k] = Boolean(v.booleanValue);
    else if ("integerValue" in v) out[k] = parseInt(v.integerValue, 10);
    else if ("doubleValue" in v) out[k] = Number(v.doubleValue);
    else out[k] = null;
  }
  return out;
}

function formatDate(iso) {
  if (!iso) return "";
  const d = new Date(iso);
  if (isNaN(d.getTime())) return iso.slice(0, 10);
  return d.toLocaleDateString(undefined, { month: "short", day: "numeric", year: "numeric" });
}

function getLocalMyThreadIds() {
  try {
    return new Set(JSON.parse(localStorage.getItem("cd3d_my_threads") || "[]"));
  } catch (_) {
    return new Set();
  }
}

function rememberMyThreadId(id) {
  const s = getLocalMyThreadIds();
  s.add(id);
  localStorage.setItem("cd3d_my_threads", JSON.stringify(Array.from(s)));
}

function sanitizeBuilderHandle(raw) {
  const trimmed = String(raw || "").trim();
  if (/cosplaydad/i.test(trimmed)) {
    return trimmed.replace(/cosplaydad/gi, "Builder").trim() || "Builder";
  }
  return trimmed || "Builder";
}

/* ==================== TABS & URL DEEP-LINK ROUTING ==================== */
function switchTab(tabName, updateUrl = true) {
  activeTab = ["models", "help", "guides", "requests"].includes(tabName) ? tabName : "models";
  ["models", "help", "guides", "requests"].forEach((t) => {
    const panel = document.getElementById(`tabPanel-${t}`);
    const btn = document.getElementById(`tabBtn-${t}`);
    if (panel) panel.style.display = t === activeTab ? "block" : "none";
    if (btn) btn.classList.toggle("active", t === activeTab);
  });
  if (activeTab === "requests" && !REQUESTS.length) {
    loadRequests();
  }
  if (updateUrl) {
    const nextUrl = activeTab === "models" ? "/" : `/?tab=${activeTab}`;
    history.replaceState(null, "", nextUrl);
    if (window.cd3dTrack) window.cd3dTrack("tab_view", activeTab);
  }
}

function handleInternalLink(event, rawHref) {
  if (event) event.preventDefault();
  closeThreadModal(false);
  const url = new URL(rawHref.replace(/&amp;/g, "&"), window.location.origin);
  history.replaceState(null, "", url.pathname + url.search);
  applyUrlRoute();
  return false;
}

async function applyUrlRoute() {
  const params = new URLSearchParams(window.location.search);
  const tab = params.get("tab");
  const tool = params.get("tool");
  const modelQ = params.get("model");
  const threadId = params.get("thread");
  const reqId = params.get("request");
  const askModel = params.get("ask");

  if (tool === "calculator") {
    switchTab("guides", false);
    setTimeout(() => {
      const el = document.getElementById("fit-calculator");
      if (el) el.scrollIntoView({ behavior: "smooth" });
    }, 80);
    return;
  }

  if (tab === "models" || tab === "guides" || tab === "requests" || tab === "help") {
    switchTab(tab, false);
  } else if (!modelQ && !askModel && !threadId && !reqId) {
    switchTab("models", false);
  }

  if (modelQ) {
    switchTab("help", false);
    const inp = document.getElementById("modelFinderInput");
    inp.value = modelQ;
    renderModelFinder();
  }

  if (askModel) {
    switchTab("help", false);
    const matched = findCatalogModel(askModel);
    openAskModal(matched ? matched.category : "", matched ? matched.display : askModel);
  }

  if (threadId) {
    openThread(threadId, false);
  } else if (reqId) {
    switchTab("requests", false);
    await loadRequests();
    openRequestDetail(reqId);
  }
}

/* ==================== CATALOG, MODEL FINDER & PDF GUIDES ==================== */
async function loadCatalog() {
  try {
    const res = await fetch("/catalog.json");
    if (res.ok) {
      CATALOG = await res.json();
    }
  } catch (err) {
    console.warn("Catalog fetch warning:", err);
  }

  const pdfCount = (CATALOG.guides || []).length;
  const badgeEl = document.getElementById("pdfCountBadge");
  if (badgeEl) badgeEl.textContent = String(pdfCount);
  const topGuideEl = document.getElementById("mwGuideCountTop");
  if (topGuideEl) topGuideEl.textContent = String(pdfCount);

  const totalEl = document.getElementById("totalModelsCount");
  if (totalEl) totalEl.textContent = String((CATALOG.models || []).length);

  // Populate autocomplete <datalist>
  const dl = document.getElementById("modelCatalogList");
  if (dl) {
    dl.innerHTML = (CATALOG.models || [])
      .map((m) => `<option value="${escapeHtml(m.display)}"></option>`)
      .join("");
  }

  renderPdfGuidesGrid();
  renderDirectoryGrid();
  renderMakerWorldExternalGrid();
}

/* ==================== MAKERWORLD-STYLE DIRECT MODELS STOREFRONT ==================== */
async function loadDirectModels() {
  try {
    const res = await fetch("/models_catalog.json");
    if (res.ok) {
      const data = await res.json();
      DIRECT_MODELS = data.models || [];
    }
  } catch (err) {
    console.warn("Direct models catalog warning:", err);
  }

  const directCountEl = document.getElementById("mwDirectCount");
  if (directCountEl) directCountEl.textContent = String(DIRECT_MODELS.length);

  const totalProfiles = DIRECT_MODELS.reduce((sum, m) => sum + ((m.profiles || []).length), 0);
  const profEl = document.getElementById("mwProfileCount");
  if (profEl) profEl.textContent = String(totalProfiles);

  renderDirectModelsGrid();
}

function setDirectFilter(filterKey) {
  activeDirectFilter = filterKey || "all";
  document.querySelectorAll("#mwFilterPills .mw-pill").forEach((btn) => {
    btn.classList.toggle("active", btn.getAttribute("data-filter") === activeDirectFilter);
  });
  renderDirectModelsGrid();
}

function handleGlobalModelSearch() {
  const inp = document.getElementById("mwGlobalSearch");
  const clr = document.getElementById("mwGlobalSearchClear");
  const q = inp ? inp.value.trim() : "";
  if (clr) clr.style.display = q ? "inline-block" : "none";
  if (activeTab !== "models") {
    switchTab("models", false);
  }
  renderDirectModelsGrid();
  renderMakerWorldExternalGrid();
}

function clearGlobalModelSearch() {
  const inp = document.getElementById("mwGlobalSearch");
  const clr = document.getElementById("mwGlobalSearchClear");
  if (inp) inp.value = "";
  if (clr) clr.style.display = "none";
  renderDirectModelsGrid();
  renderMakerWorldExternalGrid();
}

function renderDirectModelsGrid() {
  const grid = document.getElementById("mwDirectGrid");
  if (!grid) return;

  const q = (document.getElementById("mwGlobalSearch")?.value || "").trim().toLowerCase();
  const sortBy = document.getElementById("mwSortSelect")?.value || "featured";

  let items = [...DIRECT_MODELS];
  if (activeDirectFilter !== "all") {
    items = items.filter((m) => (m.filter_tags || []).includes(activeDirectFilter));
  }
  if (q) {
    items = items.filter((m) => {
      const hay = [
        m.code,
        m.title,
        m.subtitle,
        m.franchise,
        m.category,
        ...(m.tags || []),
        ...(m.badges || []),
        ...(m.profiles || []).map((p) => p.name),
      ]
        .join(" ")
        .toLowerCase();
      return hay.includes(q);
    });
  }

  if (sortBy === "newest") {
    items.sort((a, b) => String(b.published_date || "").localeCompare(String(a.published_date || "")));
  } else if (sortBy === "profiles") {
    items.sort((a, b) => (b.profiles || []).length - (a.profiles || []).length);
  } else {
    items.sort((a, b) => (a.featured_rank || 99) - (b.featured_rank || 99));
  }

  if (!items.length) {
    grid.innerHTML = `<div style="grid-column:1/-1;padding:28px;text-align:center;color:var(--muted);background:var(--mw-card);border:1px solid var(--border);border-radius:14px;">No direct-hosted models match "${escapeHtml(q || activeDirectFilter)}" — check the full MakerWorld catalog below or clear filters.</div>`;
    return;
  }

  grid.innerHTML = items
    .map((m) => {
      const primaryBadge = (m.badges && m.badges[0]) || "FREE .3MF";
      const colors = m.colors || [];
      const swatchesHtml = colors.length
        ? `<div class="mw-card-swatches" title="Filament colors included">
            ${colors
              .slice(0, 4)
              .map((c) => `<span class="mw-swatch-dot" style="background:${escapeHtml(c.hex)};" title="${escapeHtml(c.name)}"></span>`)
              .join("")}
            <span class="mw-swatch-label">${colors.length}-Color</span>
          </div>`
        : "";
      const profileChips = (m.profiles || [])
        .slice(0, 2)
        .map((p) => `<span class="mw-chip">${escapeHtml(p.badge || p.name)}</span>`)
        .join("");
      const stats = m.summary_stats || {};
      const profCount = (m.profiles || []).length;

      return `
      <a class="mw-card" href="${escapeHtml(m.url || `/model.html?id=${encodeURIComponent(m.id)}`)}">
        <div class="mw-card-media">
          <img src="${escapeHtml(m.cover_image)}" alt="${escapeHtml(m.title)}" loading="eager" />
          ${swatchesHtml}
          <span class="mw-badge-code mw-card-code-br">${escapeHtml(m.code)}</span>
        </div>
        <div class="mw-card-body">
          <div class="mw-card-eyebrow-row">
            <span class="mw-card-franchise">${escapeHtml(m.franchise || m.category || "Cosplay Prop")}</span>
            <span class="mw-badge-green">${escapeHtml(primaryBadge)}</span>
          </div>
          <h3 class="mw-card-title">${escapeHtml(m.title)}</h3>
          <p class="mw-card-desc">${escapeHtml(m.subtitle)}</p>
          <div class="mw-card-chips">
            ${profileChips}
            <span class="mw-chip">📖 PDF Guide</span>
          </div>
          <div class="mw-card-footer">
            <div class="mw-card-stats">
              <span>⏱ ${escapeHtml(stats.print_time || "Ready")}</span>
              <span>🧵 ${escapeHtml(stats.filament_g || "PLA")}</span>
            </div>
            <span class="mw-card-cta">${profCount} .3MF${profCount === 1 ? "" : "s"} →</span>
          </div>
        </div>
      </a>`;
    })
    .join("");
}

function renderMakerWorldExternalGrid() {
  const grid = document.getElementById("mwExternalGrid");
  const countEl = document.getElementById("mwLiveCatalogCount");
  const moreWrap = document.getElementById("mwExternalMoreWrap");
  if (!grid) return;

  const q = (document.getElementById("mwGlobalSearch")?.value || "").trim().toLowerCase();
  const live = (CATALOG.models || []).filter((m) => m.has_direct_mw_url);
  if (countEl) countEl.textContent = String(live.length);

  const filtered = q
    ? live.filter((m) =>
        `${m.code} ${m.title} ${m.category} ${m.display}`.toLowerCase().includes(q)
      )
    : live;

  const shown = q ? filtered.slice(0, 36) : filtered.slice(0, mwExternalLimit);
  if (!shown.length) {
    grid.innerHTML = `<div style="grid-column:1/-1;color:var(--muted);font-size:0.86rem;">No matching MakerWorld releases.</div>`;
    if (moreWrap) moreWrap.innerHTML = "";
    return;
  }

  grid.innerHTML = shown
    .map((m) => {
      const pdfBtn =
        m.guide_pdfs && m.guide_pdfs.length
          ? `<a class="btn btn-sm" href="${escapeHtml(m.guide_pdfs[0].url)}" target="_blank" rel="noopener">📄 PDF Guide</a>`
          : "";
      return `
      <div class="mw-ext-card">
        <div class="mw-ext-top">
          <span class="mw-ext-cat">${escapeHtml(m.category || "3D Model")}</span>
          <span class="mw-badge-code">${escapeHtml(m.code)}</span>
        </div>
        <h3 class="mw-ext-title">${escapeHtml(m.title)}</h3>
        <div class="mw-ext-actions">
          <a class="btn btn-sm" style="border-color:var(--mw-green-border);color:#7bf5b8;" data-model="${escapeHtml(m.folder || m.code)}" href="${escapeHtml(m.makerworld_url)}" target="_blank" rel="noopener">🟢 MakerWorld ↗</a>
          ${pdfBtn}
        </div>
      </div>`;
    })
    .join("");

  if (moreWrap) {
    if (!q && filtered.length > mwExternalLimit) {
      moreWrap.innerHTML = `<button class="btn" onclick="mwExternalLimit += 24; renderMakerWorldExternalGrid();">Show More MakerWorld Releases (${filtered.length - mwExternalLimit} remaining)</button>`;
    } else {
      moreWrap.innerHTML = "";
    }
  }
}

function findCatalogModel(queryStr) {
  if (!queryStr) return null;
  const q = queryStr.toLowerCase().trim();
  const models = CATALOG.models || [];
  return (
    models.find((m) => m.code.toLowerCase() === q || m.display.toLowerCase() === q) ||
    models.find((m) => m.folder.toLowerCase() === q) ||
    models.find((m) => m.display.toLowerCase().includes(q)) ||
    null
  );
}

function quickFindModel(q) {
  const inp = document.getElementById("modelFinderInput");
  inp.value = q;
  renderModelFinder();
}

function clearModelFinder() {
  document.getElementById("modelFinderInput").value = "";
  renderModelFinder();
}

function renderModelCardHtml(m) {
  const pdfBtns = (m.guide_pdfs || [])
    .map(
      (g) =>
        `<a class="btn btn-primary btn-sm" href="${escapeHtml(g.url)}" target="_blank" rel="noopener">${escapeHtml(g.label)}</a>`
    )
    .join("");
  const kbBtn = m.kb_thread_id
    ? `<button class="btn btn-sm" onclick="openThread('${escapeHtml(m.kb_thread_id)}')">📌 Pinned Spec Guide</button>`
    : "";
  const calcBtn =
    ["bracer", "pauldron", "mask"].includes(m.archetype)
      ? `<button class="btn btn-sm" onclick="openCalcForArchetype('${escapeHtml(m.archetype)}')">📐 Fit Calc</button>`
      : "";

  return `
    <article class="model-result-card">
      <div class="model-result-head">
        <span class="model-code-badge">${escapeHtml(m.code)}</span>
        <span style="font-size:0.74rem;color:var(--muted);">${escapeHtml(m.category)}</span>
      </div>
      <div style="font-weight:800;font-size:0.97rem;">${escapeHtml(m.title)}</div>
      <ul class="model-spec-list">
        ${(m.quick_specs || []).map((s) => `<li>${escapeHtml(s)}</li>`).join("")}
      </ul>
      <div class="model-actions">
        ${pdfBtns}
        ${kbBtn}
        ${calcBtn}
        <button class="btn btn-sm" onclick="openAskModal('${escapeHtml(m.category)}', '${escapeHtml(m.display)}')">➕ Ask Help</button>
        <a class="btn btn-sm" href="${escapeHtml(m.makerworld_url)}" target="_blank" rel="noopener">🟢 MakerWorld</a>
        <button class="btn btn-sm" onclick="copyShareLink('/?model=${encodeURIComponent(m.code)}')" title="Copy direct model support link">🔗</button>
      </div>
    </article>
  `;
}

function renderModelFinder() {
  const raw = document.getElementById("modelFinderInput").value || "";
  const q = raw.toLowerCase().trim();
  const clearBtn = document.getElementById("finderClearBtn");
  const box = document.getElementById("modelFinderResults");

  clearBtn.style.display = q ? "block" : "none";
  if (!q) {
    box.style.display = "none";
    box.innerHTML = "";
    return;
  }

  const terms = q.split(/\s+/).filter(Boolean);
  const matches = (CATALOG.models || []).filter((m) => {
    const hay = `${m.code} ${m.title} ${m.folder} ${m.category} ${(m.quick_specs || []).join(" ")}`.toLowerCase();
    return terms.every((t) => hay.includes(t));
  });

  box.style.display = "grid";
  if (!matches.length) {
    box.innerHTML = `
      <div class="model-result-card" style="grid-column:1/-1;text-align:center;padding:20px;">
        <div style="font-weight:800;">No exact model match for "${escapeHtml(raw)}"</div>
        <p style="margin:4px 0 10px;color:var(--muted);font-size:0.85rem;">Ask a direct build question or request it as a new model!</p>
        <div style="display:flex;justify-content:center;gap:8px;flex-wrap:wrap;">
          <button class="btn btn-primary btn-sm" onclick="openAskModal('', '${escapeHtml(raw)}')">➕ Ask Build Question</button>
          <button class="btn btn-sm" onclick="switchTab('requests')">💡 Request a Model</button>
        </div>
      </div>`;
    return;
  }

  box.innerHTML = matches.slice(0, 9).map(renderModelCardHtml).join("");
  if (q.length >= 2 && window.cd3dTrack) {
    clearTimeout(window._cd3dSearchTrackTimer);
    window._cd3dSearchTrackTimer = setTimeout(() => {
      window.cd3dTrack("model_find", q.slice(0, 80));
    }, 1400);
  }
}

function renderPdfGuidesGrid() {
  const el = document.getElementById("pdfGuidesGrid");
  if (!el) return;
  const guides = CATALOG.guides || [];
  if (!guides.length) {
    el.innerHTML = `<div style="color:var(--muted);">Loading PDF build guides...</div>`;
    return;
  }
  el.innerHTML = guides
    .map(
      (g) => `
      <article class="pdf-card">
        <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;">
          <span class="pill pill-cat">${escapeHtml(g.category)}</span>
          <span style="font-size:0.74rem;color:var(--muted);">PDF • ${g.size_kb} KB</span>
        </div>
        <h3>${escapeHtml(g.title)}</h3>
        <p>${escapeHtml(g.summary)}</p>
        <div style="display:flex;gap:8px;flex-wrap:wrap;margin-top:4px;">
          <a class="btn btn-primary btn-sm" href="${escapeHtml(g.pdf_url)}" target="_blank" rel="noopener">📄 Open / Download PDF</a>
          <button class="btn btn-sm" onclick="copyShareLink('${escapeHtml(g.pdf_url)}')">🔗 Copy PDF Link</button>
        </div>
      </article>`
    )
    .join("");
}

function renderDirectoryGrid() {
  const el = document.getElementById("directoryGrid");
  if (!el) return;
  const q = (document.getElementById("directorySearchInput").value || "").toLowerCase().trim();
  const terms = q.split(/\s+/).filter(Boolean);
  const list = (CATALOG.models || []).filter((m) => {
    if (!terms.length) return true;
    const hay = `${m.code} ${m.title} ${m.folder} ${m.category}`.toLowerCase();
    return terms.every((t) => hay.includes(t));
  });
  el.innerHTML = list.slice(0, 36).map(renderModelCardHtml).join("");
}

/* ==================== INTERACTIVE ARMOR & MASK FIT CALCULATOR ==================== */
function openCalcForArchetype(arch) {
  switchTab("guides");
  const sel = document.getElementById("calcType");
  if (["bracer", "pauldron", "mask"].includes(arch)) {
    sel.value = arch;
    onCalcTypeChanged();
  }
  setTimeout(() => {
    const el = document.getElementById("fit-calculator");
    if (el) el.scrollIntoView({ behavior: "smooth" });
  }, 60);
}

function onCalcTypeChanged() {
  const type = document.getElementById("calcType").value;
  const lbl = document.getElementById("calcMeasureLabel");
  const inp = document.getElementById("calcMeasureVal");
  if (type === "bracer") {
    lbl.textContent = "Snug Wrist Circumference (mm)";
    inp.value = "170";
  } else if (type === "mask") {
    lbl.textContent = "Cheekbone-to-Cheekbone Face Width (mm)";
    inp.value = "145";
  } else {
    lbl.textContent = "Upper-Arm / Deltoid Shoulder Width (mm)";
    inp.value = "155";
  }
  updateFitCalc();
}

document.getElementById("calcType").addEventListener("change", onCalcTypeChanged);

function updateFitCalc(fromUser = true) {
  const type = document.getElementById("calcType").value;
  if (fromUser && window.cd3dTrack) {
    clearTimeout(window._cd3dCalcTrackTimer);
    window._cd3dCalcTrackTimer = setTimeout(() => {
      window.cd3dTrack("calc_use", type);
    }, 1000);
  }
  const rawVal = parseFloat(document.getElementById("calcMeasureVal").value) || 160;
  const padMm = parseFloat(document.getElementById("calcPadVal").value) || 0;
  const out = document.getElementById("calcOutputBox");

  if (type === "bracer") {
    // Adult 100% baseline: 215mm tall, 63.5mm flared clear wrist width (~172mm snug wrist w/ 3mm comfort)
    const effectiveCirc = rawVal + padMm * 4.2;
    const rawPct = (effectiveCirc / 184.6) * 100;
    const pct = Math.max(65, Math.min(135, Math.round(rawPct)));
    const clearWristMm = (63.5 * (pct / 100)).toFixed(1);
    const heightMm = Math.round(215 * (pct / 100));
    const slotMm = (27.8 * (pct / 100)).toFixed(1);
    const fitsOneInch = parseFloat(slotMm) >= 25.5;

    out.innerHTML = `
      <div style="font-size:0.78rem;color:var(--muted);font-weight:700;text-transform:uppercase;">Recommended Bambu Studio Uniform Scale</div>
      <div class="calc-big-num">${pct}% <span style="font-size:0.95rem;color:var(--text);font-weight:700;">(X = ${pct}%, Y = ${pct}%, Z = ${pct}%)</span></div>
      <div style="font-size:0.86rem;color:#cbd5e1;">
        • Flared Inner Wrist Clearance: <b>${clearWristMm} mm</b> • Bracer Length: <b>${heightMm} mm</b><br/>
        • Recessed Diamond Strap Slot Width: <b>${slotMm} mm</b>
      </div>
      <div>
        ${
          fitsOneInch
            ? `<span class="pill pill-solved">✅ Standard 1-Inch (25.4 mm) Webbing &amp; Buckles Fit Cleanly</span>`
            : `<span class="pill pill-open">⚠️ Use 3/4-Inch (19 mm) Elastic/Webbing &amp; Buckles (Slot is ${slotMm} mm)</span>`
        }
      </div>
    `;
  } else if (type === "mask") {
    // Adult cosplay head mannequin baseline: 145mm cheekbone width + 3mm default liner
    const targetInner = rawVal + padMm * 2;
    const pct = Math.max(75, Math.min(125, Math.round((targetInner / 151.0) * 100)));
    const innerWidthMm = (151.0 * (pct / 100)).toFixed(1);
    const claspSlotMm = (26.4 * (pct / 100)).toFixed(1);
    const fitsOneInch = parseFloat(claspSlotMm) >= 25.4;

    out.innerHTML = `
      <div style="font-size:0.78rem;color:var(--muted);font-weight:700;text-transform:uppercase;">Recommended Mask Uniform Scale</div>
      <div class="calc-big-num">${pct}% <span style="font-size:0.95rem;color:var(--text);font-weight:700;">(Uniform X / Y / Z)</span></div>
      <div style="font-size:0.86rem;color:#cbd5e1;">
        • Inner Cheekbone Shell Width: <b>${innerWidthMm} mm</b> (includes ${padMm} mm/side liner allowance)<br/>
        • Wig-Safe Clasp / Strap Bridge Width: <b>${claspSlotMm} mm</b>
      </div>
      <div>
        ${
          fitsOneInch
            ? `<span class="pill pill-solved">✅ 1-Inch (25.4 mm) Elastic &amp; Wig-Safe Clasps Fit</span>`
            : `<span class="pill pill-open">⚠️ Use 3/4-Inch (19 mm) Elastic Strap</span>`
        }
      </div>
    `;
  } else {
    // Shoulder Pauldron baseline: 220mm outer span for ~155mm deltoid width + 3mm liner, 26.0mm footman bridges
    const targetSpan = rawVal + padMm * 2;
    const pct = Math.max(75, Math.min(130, Math.round((targetSpan / 161.0) * 100)));
    const outerSpanMm = Math.round(220 * (pct / 100));
    const loopMm = (26.0 * (pct / 100)).toFixed(1);
    const fitsOneInch = parseFloat(loopMm) >= 25.4;

    out.innerHTML = `
      <div style="font-size:0.78rem;color:var(--muted);font-weight:700;text-transform:uppercase;">Recommended Pauldron Uniform Scale</div>
      <div class="calc-big-num">${pct}% <span style="font-size:0.95rem;color:var(--text);font-weight:700;">(Outer Span: ${outerSpanMm} mm)</span></div>
      <div style="font-size:0.86rem;color:#cbd5e1;">
        • 3-Point Underside Footman-Bridge Opening: <b>${loopMm} mm</b><br/>
        • Tip: Print <code>_Clean_mm.stl</code> if mounting via custom Velcro/D-ring harness below 88%.
      </div>
      <div>
        ${
          fitsOneInch
            ? `<span class="pill pill-solved">✅ 1-Inch (25.4 mm) Nylon Webbing Fits Footman Bridges</span>`
            : `<span class="pill pill-open">⚠️ Use 3/4-Inch (19 mm) Webbing Through Footman Bridges</span>`
        }
      </div>
    `;
  }
}

/* ==================== WORKSHOP SERIES CARDS ==================== */
function renderSeriesShowcase() {
  const gridEl = document.getElementById("seriesGrid");
  if (!gridEl) return;
  gridEl.innerHTML = SERIES_CARDS.map((c, idx) => `
    <article class="series-card">
      <div class="series-media" onclick="openLightbox('${c.img}')">
        <span class="series-badge">${escapeHtml(c.badge)}</span>
        <img src="${c.img}" alt="${escapeHtml(c.title)}" loading="lazy" />
      </div>
      <div class="series-body">
        <h3>${escapeHtml(c.title)}</h3>
        <p>${escapeHtml(c.desc)}</p>
        <div class="series-actions">
          <button class="btn btn-sm" onclick="filterToSeries(${idx})">📖 Filter Q&amp;A</button>
          <button class="btn btn-sm" onclick="quickFindFromSeries(${idx})">🔎 Specs &amp; PDFs</button>
          <button class="btn btn-primary btn-sm" onclick="askForSeries(${idx})">➕ Ask Help</button>
        </div>
      </div>
    </article>
  `).join("");
}

function filterToSeries(idx) {
  const c = SERIES_CARDS[idx];
  setCategory(c.category);
  document.getElementById("forum-section").scrollIntoView({ behavior: "smooth" });
}

function quickFindFromSeries(idx) {
  const c = SERIES_CARDS[idx];
  quickFindModel(c.finderQuery);
  window.scrollTo({ top: 0, behavior: "smooth" });
}

function askForSeries(idx) {
  const c = SERIES_CARDS[idx];
  openAskModal(c.category, c.modelHint);
}

/* ==================== FILE HELP Q&A THREADS ==================== */
function renderCategoryPills() {
  const el = document.getElementById("catPills");
  if (!el) return;
  el.innerHTML = CATEGORIES.map(([val, label]) => `
    <button class="cat-pill ${activeCat === val ? "active" : ""}" onclick="setCategory(${JSON.stringify(val).replace(/"/g, "&quot;")})">${escapeHtml(label)}</button>
  `).join("");
}

function setCategory(cat) {
  activeCat = cat;
  renderCategoryPills();
  renderThreads();
}

async function loadThreads(toastOnDone = false) {
  try {
    const res = await fetch(`${DB_BASE}/cosplaydad_support?pageSize=200&${THREAD_LIST_MASK}`);
    const data = await res.json();
    THREADS = (data.documents || []).map(fromFsDoc);
    THREADS.sort((a, b) => {
      if (Boolean(a.pinned) !== Boolean(b.pinned)) return a.pinned ? -1 : 1;
      const ta = a.updated_at || a.created_at || "";
      const tb = b.updated_at || b.created_at || "";
      return tb.localeCompare(ta);
    });
    renderThreads();
    if (toastOnDone) showToast("Refreshed support feed!");
  } catch (err) {
    document.getElementById("threadList").innerHTML =
      `<div style="padding:28px;text-align:center;color:#fca5a5;">Could not load threads right now. Please refresh in a moment.</div>`;
  }
}

function statusPillHtml(t) {
  const st = t.status || "open";
  if (st === "solved") return `<span class="pill pill-solved">✅ Solved</span>`;
  if (st === "answered" || t.has_official_reply) return `<span class="pill pill-answered">🛡️ Official Reply</span>`;
  if (st === "needs_followup") return `<span class="pill pill-open">💬 Follow-Up Open</span>`;
  return `<span class="pill pill-open">⏳ Open Question</span>`;
}

function getThreadListThumb(t) {
  const g = GUIDE_MEDIA_MAP[t.id];
  return g && g.length ? g[0] : "";
}

function isMyThread(t) {
  if (currentUser && t.author_uid && t.author_uid === currentUser.uid) return true;
  return getLocalMyThreadIds().has(t.id);
}

function renderThreads() {
  const q = (document.getElementById("searchInput").value || "").toLowerCase().trim();
  const filtered = THREADS.filter((t) => {
    if (activeCat === "open_only" && (t.status === "solved" || t.has_official_reply)) return false;
    if (activeCat === "solved_only" && t.status !== "solved" && !t.has_official_reply) return false;
    if (activeCat === "mine_only" && !isMyThread(t)) return false;
    if (!["all", "open_only", "solved_only", "mine_only"].includes(activeCat) && t.category !== activeCat) return false;
    if (q) {
      const hay = `${t.title} ${t.body} ${t.category} ${t.model_ref || ""} ${t.model_code || ""} ${t.author_name}`.toLowerCase();
      if (!hay.includes(q)) return false;
    }
    return true;
  });

  const listEl = document.getElementById("threadList");
  if (!filtered.length) {
    const emptyMsg =
      activeCat === "mine_only"
        ? "Questions you post on this device (or while signed in) will appear right here so you never lose track of replies!"
        : "Have a build, sizing, slicer, or LED wiring question on this topic? Post it and @CosplayDad3D will reply with exact specs.";
    listEl.innerHTML = `
      <div style="background:var(--card);border:1px solid var(--border);border-radius:14px;padding:30px;text-align:center;">
        <h3 style="margin:0 0 8px;">No matching threads yet</h3>
        <p style="color:var(--muted);margin:0 0 15px;font-size:0.89rem;">${escapeHtml(emptyMsg)}</p>
        <button class="btn btn-primary" onclick="openAskModal('${escapeHtml(activeCat)}')">➕ Ask a Build Question</button>
      </div>`;
    return;
  }

  listEl.innerHTML = filtered.map((t) => {
    const thumb = getThreadListThumb(t);
    const hasPhoto = Boolean(t.has_image || thumb);
    const mineBadge = isMyThread(t) ? `<span class="pill pill-progress">👤 Your Post</span>` : "";
    return `
    <article class="thread-card ${t.pinned ? "pinned" : ""}" onclick="openThread('${escapeHtml(t.id)}')">
      <div class="thread-main">
        <div class="thread-meta-top">
          <div class="tag-group">
            ${t.pinned ? `<span class="pill pill-pin">📌 Pinned Guide</span>` : ""}
            ${mineBadge}
            <span class="pill pill-cat">${escapeHtml(t.category || "General")}</span>
            ${t.model_ref ? `<span class="pill" style="background:rgba(255,255,255,0.06);color:var(--muted);">${escapeHtml(t.model_ref)}</span>` : ""}
          </div>
          ${statusPillHtml(t)}
        </div>
        <h3 class="thread-title">${escapeHtml(t.title)}</h3>
        <p class="thread-excerpt">${escapeHtml(t.body)}</p>
        <div class="thread-footer">
          <span>By <b>${escapeHtml(t.author_name || "Builder")}</b> • ${formatDate(t.created_at)}</span>
          <span>${hasPhoto ? "📷 Photo/Diagram • " : ""}💬 ${t.reply_count || 0} ${(t.reply_count === 1) ? "reply" : "replies"}</span>
        </div>
      </div>
      ${thumb ? `<div class="thread-thumb"><img src="${thumb}" alt="Guide preview" loading="lazy" /></div>` : ""}
    </article>`;
  }).join("");
}

/* ==================== ASK QUESTION MODAL + PRE-SUBMIT DEFLECTION ==================== */
function openAskModal(prefillCat = "", prefillModel = "") {
  const savedName = localStorage.getItem("cd3d_author_name") || (currentUser && currentUser.displayName) || "";
  if (savedName) document.getElementById("qAuthor").value = sanitizeBuilderHandle(savedName);
  if (prefillCat && !["all", "open_only", "solved_only", "mine_only"].includes(prefillCat)) {
    document.getElementById("qCategory").value = prefillCat;
  }
  document.getElementById("qModelRef").value = prefillModel || "";
  handleAskModelInput();
  document.getElementById("askModal").classList.add("open");
}

function closeAskModal() {
  document.getElementById("askModal").classList.remove("open");
}

function handleAskModelInput() {
  const val = document.getElementById("qModelRef").value.trim();
  const box = document.getElementById("askDeflectBox");
  const matched = val.length >= 2 ? findCatalogModel(val) : null;
  if (!matched) {
    box.style.display = "none";
    box.innerHTML = "";
    return;
  }

  document.getElementById("qCategory").value = matched.category;
  const pdfLinks = (matched.guide_pdfs || [])
    .map(
      (g) =>
        `<a class="btn btn-primary btn-sm" href="${escapeHtml(g.url)}" target="_blank" rel="noopener">${escapeHtml(g.label)}</a>`
    )
    .join("");
  const kbLink = matched.kb_thread_id
    ? `<button type="button" class="btn btn-sm" onclick="closeAskModal();openThread('${escapeHtml(matched.kb_thread_id)}')">📌 Read Pinned Engineering Guide</button>`
    : "";

  box.style.display = "block";
  box.innerHTML = `
    <h4>⚡ Instant Specs &amp; Build Guides for ${escapeHtml(matched.display)}</h4>
    <ul class="model-spec-list" style="margin-bottom:8px;">
      ${(matched.quick_specs || []).map((s) => `<li>${escapeHtml(s)}</li>`).join("")}
    </ul>
    <div style="display:flex;gap:7px;flex-wrap:wrap;">
      ${pdfLinks}
      ${kbLink}
    </div>
  `;
}

function previewPhoto(event, targetKind) {
  const file = event.target.files && event.target.files[0];
  const clearPreview = () => {
    if (targetKind === "ask") {
      stagedAskImage = "";
      document.getElementById("qPhotoPreviewWrap").style.display = "none";
    } else if (targetKind === "reply") {
      stagedReplyImage = "";
      const w = document.getElementById("repPhotoPreviewWrap");
      if (w) w.style.display = "none";
    } else if (targetKind === "req") {
      stagedReqImage = "";
      document.getElementById("reqPhotoPreviewWrap").style.display = "none";
    }
  };
  if (!file) return clearPreview();

  const reader = new FileReader();
  reader.onload = (ev) => {
    const img = new Image();
    img.onload = () => {
      const maxDim = 960;
      let { width, height } = img;
      if (Math.max(width, height) > maxDim) {
        const sc = maxDim / Math.max(width, height);
        width = Math.round(width * sc);
        height = Math.round(height * sc);
      }
      const canvas = document.createElement("canvas");
      canvas.width = width;
      canvas.height = height;
      const ctx = canvas.getContext("2d");
      ctx.drawImage(img, 0, 0, width, height);
      const dataUrl = canvas.toDataURL("image/jpeg", 0.76);

      if (targetKind === "ask") {
        stagedAskImage = dataUrl;
        document.getElementById("qPhotoPreview").src = dataUrl;
        document.getElementById("qPhotoPreviewWrap").style.display = "block";
      } else if (targetKind === "reply") {
        stagedReplyImage = dataUrl;
        document.getElementById("repPhotoPreview").src = dataUrl;
        document.getElementById("repPhotoPreviewWrap").style.display = "block";
      } else if (targetKind === "req") {
        stagedReqImage = dataUrl;
        document.getElementById("reqPhotoPreview").src = dataUrl;
        document.getElementById("reqPhotoPreviewWrap").style.display = "block";
      }
    };
    img.src = ev.target.result;
  };
  reader.readAsDataURL(file);
}

async function submitQuestion(event) {
  event.preventDefault();
  const btn = document.getElementById("qSubmitBtn");
  btn.disabled = true;
  btn.textContent = "Posting...";

  const author_name = sanitizeBuilderHandle(document.getElementById("qAuthor").value);
  const category = document.getElementById("qCategory").value;
  const model_ref = document.getElementById("qModelRef").value.trim();
  const matchedModel = findCatalogModel(model_ref);
  const model_code = matchedModel ? matchedModel.code : "";
  const title = document.getElementById("qTitle").value.trim();
  const body = document.getElementById("qBody").value.trim();
  localStorage.setItem("cd3d_author_name", author_name);

  const nowIso = new Date().toISOString();
  const fields = {
    title: toFsVal(title),
    body: toFsVal(body),
    category: toFsVal(category),
    model_ref: toFsVal(model_ref),
    model_code: toFsVal(model_code),
    author_name: toFsVal(author_name),
    author_uid: toFsVal(currentUser ? currentUser.uid : ""),
    status: toFsVal("open"),
    pinned: toFsVal(false),
    has_official_reply: toFsVal(false),
    has_image: toFsVal(Boolean(stagedAskImage)),
    reply_count: toFsVal(0),
    created_at: toFsVal(nowIso),
    updated_at: toFsVal(nowIso),
  };
  if (stagedAskImage) {
    fields.image_data = toFsVal(stagedAskImage);
  }

  try {
    const headers = await getAuthHeaders();
    const res = await fetch(`${DB_BASE}/cosplaydad_support`, {
      method: "POST",
      headers,
      body: JSON.stringify({ fields }),
    });
    if (!res.ok) throw new Error(await res.text());
    const created = fromFsDoc(await res.json());
    rememberMyThreadId(created.id);

    document.getElementById("askForm").reset();
    stagedAskImage = "";
    document.getElementById("qPhotoPreviewWrap").style.display = "none";
    document.getElementById("askDeflectBox").style.display = "none";
    closeAskModal();
    showToast("✅ Posted! Saved under 'My Questions' & link ready to bookmark.");
    await loadThreads();
    openThread(created.id);
  } catch (err) {
    showToast("Could not post question — check fields and try again.");
  } finally {
    btn.disabled = false;
    btn.textContent = "🚀 Post Question";
  }
}

/* ==================== THREAD VIEW MODAL + PHOTO FOLLOW-UPS ==================== */
async function openThread(threadId, updateUrl = true) {
  const modal = document.getElementById("threadModal");
  const bodyEl = document.getElementById("threadModalBody");
  modal.classList.add("open");
  stagedReplyImage = "";
  bodyEl.innerHTML = `<div style="padding:24px;text-align:center;color:var(--muted);">Loading thread &amp; diagrams...</div>`;

  if (updateUrl) {
    history.replaceState(null, "", `/?thread=${encodeURIComponent(threadId)}`);
  }
  if (window.cd3dTrack) window.cd3dTrack("thread_open", threadId);

  try {
    const [docRes, repRes] = await Promise.all([
      fetch(`${DB_BASE}/cosplaydad_support/${encodeURIComponent(threadId)}`),
      fetch(`${DB_BASE}/cosplaydad_support/${encodeURIComponent(threadId)}/replies?pageSize=100`),
    ]);
    if (!docRes.ok) throw new Error("Thread not found");
    const t = fromFsDoc(await docRes.json());
    const repData = await repRes.json();
    const replies = (repData.documents || []).map(fromFsDoc);
    replies.sort((a, b) => (a.created_at || "").localeCompare(b.created_at || ""));

    const savedName = sanitizeBuilderHandle(
      localStorage.getItem("cd3d_author_name") || (currentUser && currentUser.displayName) || ""
    );
    const extraImgs = GUIDE_MEDIA_MAP[t.id] || [];
    const matchedModel = findCatalogModel(t.model_code || t.model_ref);
    const relatedPdfs = matchedModel ? matchedModel.guide_pdfs || [] : [];

    bodyEl.innerHTML = `
      <div class="modal-header">
        <div>
          <div class="tag-group" style="margin-bottom:8px;">
            <span class="pill pill-cat">${escapeHtml(t.category || "General")}</span>
            ${t.model_ref ? `<span class="pill" style="background:rgba(255,255,255,0.06);color:var(--muted);">${escapeHtml(t.model_ref)}</span>` : ""}
            ${statusPillHtml(t)}
          </div>
          <h2 style="margin:0;font-size:1.25rem;">${escapeHtml(t.title)}</h2>
          <div style="font-size:0.8rem;color:var(--muted);margin-top:4px;display:flex;align-items:center;gap:10px;flex-wrap:wrap;">
            <span>Posted by <b>${escapeHtml(t.author_name)}</b> • ${formatDate(t.created_at)}</span>
            <button class="btn btn-sm" style="padding:3px 9px;font-size:0.74rem;" onclick="copyShareLink('/?thread=${encodeURIComponent(t.id)}')">🔗 Copy Thread Link</button>
          </div>
        </div>
        <button class="close-btn" onclick="closeThreadModal()">✕</button>
      </div>

      ${
        relatedPdfs.length
          ? `<div class="deflect-box" style="margin-bottom:13px;display:flex;align-items:center;justify-content:space-between;gap:10px;flex-wrap:wrap;">
              <span>📄 <b>Official Build Guides for ${escapeHtml(matchedModel.code)}:</b></span>
              <div style="display:flex;gap:7px;flex-wrap:wrap;">
                ${relatedPdfs.map((g) => `<a class="btn btn-primary btn-sm" href="${escapeHtml(g.url)}" target="_blank" rel="noopener">${escapeHtml(g.label)}</a>`).join("")}
              </div>
            </div>`
          : ""
      }

      <div class="post-body">
        ${formatRichText(t.body)}
        ${t.image_data ? `<div style="margin-top:12px;"><img src="${t.image_data}" class="attached-img" onclick="openLightbox(this.src)" alt="Attached build photo" /></div>` : ""}
        ${extraImgs.length ? `<div class="guide-gallery">${extraImgs.map((u) => `<img src="${u}" onclick="openLightbox('${u}')" alt="Reference diagram" />`).join("")}</div>` : ""}
      </div>

      <h3 style="font-size:0.94rem;margin:18px 0 10px;color:var(--muted);">
        💬 Replies &amp; Solutions (${replies.length})
      </h3>

      <div class="replies-stack">
        ${
          replies.length
            ? replies
                .map(
                  (r) => `
          <div class="reply-card ${r.is_official ? "official" : ""}">
            <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;margin-bottom:8px;flex-wrap:wrap;">
              <div style="display:flex;align-items:center;gap:8px;">
                <b>${escapeHtml(r.author_name)}</b>
                ${r.is_official ? `<span class="official-badge">🛡️ Official @CosplayDad3D</span>` : ""}
              </div>
              <span style="font-size:0.76rem;color:var(--muted);">${formatDate(r.created_at)}</span>
            </div>
            <div class="rich-text">${formatRichText(r.body)}</div>
            ${r.image_data ? `<div style="margin-top:10px;"><img src="${r.image_data}" class="attached-img" style="max-height:280px;" onclick="openLightbox(this.src)" alt="Reply photo" /></div>` : ""}
          </div>
        `
                )
                .join("")
            : `<div style="color:var(--muted);font-size:0.87rem;padding:6px 0;">No replies yet — bookmark your thread link above or check 'My Questions' soon!</div>`
        }
      </div>

      <form onsubmit="submitFollowupReply(event, '${escapeHtml(t.id)}')" class="form-grid" style="border-top:1px solid var(--border);padding-top:15px;">
        <div class="form-row-2">
          <div>
            <label class="field-label">Your Name *</label>
            <input id="repAuthor" class="field" required maxlength="60" value="${escapeHtml(savedName === "Builder" ? "" : savedName)}" placeholder="Your name or handle" />
          </div>
          <div>
            <label class="field-label">Attach Follow-Up Photo (Optional)</label>
            <input type="file" accept="image/*" class="field" style="padding:7px;" onchange="previewPhoto(event, 'reply')" />
          </div>
        </div>
        <div id="repPhotoPreviewWrap" style="display:none;">
          <img id="repPhotoPreview" class="attached-img" style="max-height:160px;" alt="Follow-up preview" />
        </div>
        <div>
          <label class="field-label">Add a Reply, Measurement or Follow-Up Question *</label>
          <textarea id="repBody" class="field" style="min-height:82px;" required minlength="2" maxlength="8000" placeholder="Share a follow-up measurement, slicer screenshot note, or tip..."></textarea>
        </div>
        <div style="display:flex;justify-content:flex-end;">
          <button type="submit" id="repSubmitBtn" class="btn btn-primary btn-sm">💬 Post Reply</button>
        </div>
      </form>
    `;
  } catch (err) {
    bodyEl.innerHTML = `<div style="padding:24px;text-align:center;color:#fca5a5;">Thread not found or unavailable. <button class="btn btn-sm" onclick="closeThreadModal()">Close</button></div>`;
  }
}

function closeThreadModal(restoreUrl = true) {
  document.getElementById("threadModal").classList.remove("open");
  if (restoreUrl) {
    history.replaceState(null, "", activeTab === "help" ? "/" : `/?tab=${activeTab}`);
  }
}

async function submitFollowupReply(event, threadId) {
  event.preventDefault();
  const btn = document.getElementById("repSubmitBtn");
  btn.disabled = true;
  btn.textContent = "Posting...";

  const author_name = sanitizeBuilderHandle(document.getElementById("repAuthor").value);
  const body = document.getElementById("repBody").value.trim();
  localStorage.setItem("cd3d_author_name", author_name);
  const nowIso = new Date().toISOString();

  try {
    const headers = await getAuthHeaders();
    const replyFields = {
      author_name: toFsVal(author_name),
      author_uid: toFsVal(currentUser ? currentUser.uid : ""),
      body: toFsVal(body),
      is_official: toFsVal(false),
      created_at: toFsVal(nowIso),
    };
    if (stagedReplyImage) {
      replyFields.image_data = toFsVal(stagedReplyImage);
    }

    const r1 = await fetch(`${DB_BASE}/cosplaydad_support/${encodeURIComponent(threadId)}/replies`, {
      method: "POST",
      headers,
      body: JSON.stringify({ fields: replyFields }),
    });
    if (!r1.ok) throw new Error(await r1.text());

    // Fetch latest parent counters so updateMask preserves image_data & has_official_reply
    const curRes = await fetch(`${DB_BASE}/cosplaydad_support/${encodeURIComponent(threadId)}?${THREAD_LIST_MASK}`);
    if (curRes.ok) {
      const cur = fromFsDoc(await curRes.json());
      const nextCount = (parseInt(cur.reply_count, 10) || 0) + 1;
      const nextStatus = cur.pinned ? cur.status || "solved" : "needs_followup";
      const mask = "updateMask.fieldPaths=reply_count&updateMask.fieldPaths=updated_at&updateMask.fieldPaths=status";
      await fetch(`${DB_BASE}/cosplaydad_support/${encodeURIComponent(threadId)}?${mask}`, {
        method: "PATCH",
        headers,
        body: JSON.stringify({
          fields: {
            reply_count: toFsVal(nextCount),
            updated_at: toFsVal(nowIso),
            status: toFsVal(nextStatus),
          },
        }),
      });
    }

    rememberMyThreadId(threadId);
    stagedReplyImage = "";
    showToast("Reply posted!");
    await loadThreads();
    await openThread(threadId, false);
  } catch (err) {
    showToast("Could not post reply — please try again.");
  }
}

/* ==================== LOGGED-IN MODEL REQUESTS & 1-PER-USER UPVOTES ==================== */
function renderRequestTypePills() {
  const el = document.getElementById("reqTypePills");
  if (!el) return;
  el.innerHTML = REQUEST_TYPES.map(([val, label]) => `
    <button class="cat-pill ${activeReqType === val ? "active" : ""}" onclick="setRequestType(${JSON.stringify(val).replace(/"/g, "&quot;")})">${escapeHtml(label)}</button>
  `).join("");
}

function setRequestType(rt) {
  activeReqType = rt;
  renderRequestTypePills();
  renderRequests();
}

async function loadRequests(toastOnDone = false) {
  try {
    const res = await fetch(`${DB_BASE}/cosplaydad_requests?pageSize=200&${REQ_LIST_MASK}`);
    const data = await res.json();
    REQUESTS = (data.documents || []).map(fromFsDoc);
    if (currentUser) {
      await syncUserVotes();
    }
    renderRequests();
    if (toastOnDone) showToast("Updated request board!");
  } catch (err) {
    document.getElementById("requestList").innerHTML =
      `<div style="padding:28px;text-align:center;color:#fca5a5;">Could not load model requests right now.</div>`;
  }
}

async function syncUserVotes() {
  MY_VOTED_REQ_IDS.clear();
  if (!currentUser || !REQUESTS.length) return;
  const uid = currentUser.uid;
  await Promise.all(
    REQUESTS.map(async (r) => {
      try {
        const vr = await fetch(`${DB_BASE}/cosplaydad_requests/${encodeURIComponent(r.id)}/votes/${encodeURIComponent(uid)}`);
        if (vr.ok) MY_VOTED_REQ_IDS.add(r.id);
      } catch (_) {}
    })
  );
}

function requestStatusPill(r) {
  const st = r.status || "open";
  if (st === "published") return `<span class="pill pill-solved">🟢 Published on MakerWorld!</span>`;
  if (st === "in_progress") return `<span class="pill pill-progress">🛠️ In Modeling / Test Print</span>`;
  if (st === "considering") return `<span class="pill pill-answered">👀 Under Review</span>`;
  return `<span class="pill pill-open">💡 Open for Votes</span>`;
}

function renderRequests() {
  const listEl = document.getElementById("requestList");
  if (!listEl) return;
  const q = (document.getElementById("reqSearchInput").value || "").toLowerCase().trim();
  const sortMode = document.getElementById("reqSortSelect").value;

  const filtered = REQUESTS.filter((r) => {
    if (activeReqType !== "all" && r.request_type !== activeReqType) return false;
    if (q) {
      const hay = `${r.title} ${r.body} ${r.request_type} ${r.author_name} ${r.official_note || ""}`.toLowerCase();
      if (!hay.includes(q)) return false;
    }
    return true;
  });

  filtered.sort((a, b) => {
    if (sortMode === "newest") {
      return (b.created_at || "").localeCompare(a.created_at || "");
    }
    if (sortMode === "building") {
      const rank = { published: 3, in_progress: 2, considering: 1, open: 0 };
      const diff = (rank[b.status] || 0) - (rank[a.status] || 0);
      if (diff !== 0) return diff;
    }
    const vd = (b.vote_count || 0) - (a.vote_count || 0);
    if (vd !== 0) return vd;
    return (b.created_at || "").localeCompare(a.created_at || "");
  });

  if (!filtered.length) {
    listEl.innerHTML = `
      <div style="background:var(--card);border:1px solid var(--border);border-radius:14px;padding:32px;text-align:center;">
        <h3 style="margin:0 0 8px;">No model requests in this category yet</h3>
        <p style="color:var(--muted);margin:0 0 15px;font-size:0.89rem;">Be the first to pitch a cosplay prop, armor piece, mask, or OpenSCAD generator!</p>
        <button class="btn btn-ember" onclick="openRequestModal()">➕ Submit First Request</button>
      </div>`;
    return;
  }

  listEl.innerHTML = filtered
    .map((r) => {
      const voted = MY_VOTED_REQ_IDS.has(r.id);
      return `
      <article class="request-card">
        <button class="vote-btn ${voted ? "voted" : ""}" onclick="toggleRequestVote(event, '${escapeHtml(r.id)}')" title="${voted ? "Remove vote" : "Upvote this model idea"}">
          <span>▲</span>
          <span class="vote-count">${r.vote_count || 1}</span>
          <span class="vote-label">${voted ? "Voted" : "Vote"}</span>
        </button>
        <div class="thread-main" style="cursor:pointer;" onclick="openRequestDetail('${escapeHtml(r.id)}')">
          <div class="thread-meta-top">
            <div class="tag-group">
              <span class="pill pill-cat">${escapeHtml(r.request_type || "Model Idea")}</span>
              ${requestStatusPill(r)}
            </div>
            <span style="font-size:0.75rem;color:var(--muted);">${formatDate(r.created_at)}</span>
          </div>
          <h3 class="thread-title">${escapeHtml(r.title)}</h3>
          <p class="thread-excerpt">${escapeHtml(r.body)}</p>
          ${
            r.official_note
              ? `<div style="margin:8px 0;padding:8px 11px;border-radius:9px;background:rgba(16,185,129,0.1);border:1px solid rgba(16,185,129,0.35);font-size:0.82rem;color:#d1fae5;">
                  <b>🛡️ @CosplayDad3D:</b> ${escapeHtml(r.official_note)}
                </div>`
              : ""
          }
          <div class="thread-footer">
            <span>Requested by <b>${escapeHtml(r.author_name || "Builder")}</b></span>
            <span>${r.has_image ? "📷 Reference Attached • " : ""}${r.makerworld_url ? "🟢 Live on MakerWorld!" : "Click for details"}</span>
          </div>
        </div>
      </article>`;
    })
    .join("");
}

function openRequestModal() {
  if (!currentUser) {
    return openAuthModal(
      "Sign in with Google or Email to submit a model request and prevent spam.",
      () => openRequestModal()
    );
  }
  const defaultHandle = sanitizeBuilderHandle(
    localStorage.getItem("cd3d_author_name") ||
      currentUser.displayName ||
      (currentUser.email ? currentUser.email.split("@")[0] : "Builder")
  );
  document.getElementById("reqAuthor").value = defaultHandle;
  document.getElementById("reqSignedInAs").textContent = currentUser.email || defaultHandle;
  document.getElementById("requestModal").classList.add("open");
}

function closeRequestModal() {
  document.getElementById("requestModal").classList.remove("open");
}

async function submitModelRequest(event) {
  event.preventDefault();
  if (!currentUser) return openAuthModal("Please sign in first.", () => openRequestModal());

  const btn = document.getElementById("reqSubmitBtn");
  btn.disabled = true;
  btn.textContent = "Publishing...";

  const author_name = sanitizeBuilderHandle(document.getElementById("reqAuthor").value);
  const request_type = document.getElementById("reqType").value;
  const title = document.getElementById("reqTitle").value.trim();
  const body = document.getElementById("reqBody").value.trim();
  localStorage.setItem("cd3d_author_name", author_name);

  const nowIso = new Date().toISOString();
  const reqId = `req_${Date.now().toString(36)}_${Math.random().toString(36).slice(2, 7)}`;

  const reqFields = {
    title: toFsVal(title),
    body: toFsVal(body),
    request_type: toFsVal(request_type),
    author_name: toFsVal(author_name),
    author_uid: toFsVal(currentUser.uid),
    status: toFsVal("open"),
    vote_count: toFsVal(1),
    official_note: toFsVal(""),
    makerworld_url: toFsVal(""),
    has_image: toFsVal(Boolean(stagedReqImage)),
    created_at: toFsVal(nowIso),
    updated_at: toFsVal(nowIso),
  };
  if (stagedReqImage) {
    reqFields.image_data = toFsVal(stagedReqImage);
  }

  const writes = [
    {
      update: {
        name: `${DOC_ROOT}/cosplaydad_requests/${reqId}`,
        fields: reqFields,
      },
      currentDocument: { exists: false },
    },
    {
      update: {
        name: `${DOC_ROOT}/cosplaydad_requests/${reqId}/votes/${currentUser.uid}`,
        fields: { created_at: toFsVal(nowIso) },
      },
      currentDocument: { exists: false },
    },
  ];

  try {
    const headers = await getAuthHeaders();
    const res = await fetch(COMMIT_URL, {
      method: "POST",
      headers,
      body: JSON.stringify({ writes }),
    });
    if (!res.ok) throw new Error(await res.text());

    document.getElementById("requestForm").reset();
    stagedReqImage = "";
    document.getElementById("reqPhotoPreviewWrap").style.display = "none";
    closeRequestModal();
    showToast("💡 Model request published!");
    await loadRequests();
  } catch (err) {
    showToast("Could not submit request — check fields and try again.");
  } finally {
    btn.disabled = false;
    btn.textContent = "💡 Publish Request";
  }
}

async function toggleRequestVote(event, reqId) {
  if (event) event.stopPropagation();
  if (!currentUser) {
    return openAuthModal(
      "Sign in (1 tap) to upvote community model requests!",
      () => toggleRequestVote(null, reqId)
    );
  }

  try {
    const headers = await getAuthHeaders();
    const fullRes = await fetch(`${DB_BASE}/cosplaydad_requests/${encodeURIComponent(reqId)}`);
    if (!fullRes.ok) return;
    const rawDoc = await fullRes.json();
    const r = fromFsDoc(rawDoc);

    const voteDocPath = `${DOC_ROOT}/cosplaydad_requests/${reqId}/votes/${currentUser.uid}`;
    const alreadyVoted = MY_VOTED_REQ_IDS.has(reqId);
    const curCount = parseInt(r.vote_count, 10) || 0;
    const nextCount = alreadyVoted ? Math.max(0, curCount - 1) : curCount + 1;

    const updatedFields = { ...(rawDoc.fields || {}), vote_count: toFsVal(nextCount) };
    const voteWrite = alreadyVoted
      ? { delete: voteDocPath }
      : {
          update: {
            name: voteDocPath,
            fields: { created_at: toFsVal(new Date().toISOString()) },
          },
          currentDocument: { exists: false },
        };

    const commitRes = await fetch(COMMIT_URL, {
      method: "POST",
      headers,
      body: JSON.stringify({
        writes: [
          voteWrite,
          {
            update: {
              name: `${DOC_ROOT}/cosplaydad_requests/${reqId}`,
              fields: updatedFields,
            },
          },
        ],
      }),
    });
    if (!commitRes.ok) throw new Error(await commitRes.text());

    if (alreadyVoted) MY_VOTED_REQ_IDS.delete(reqId);
    else MY_VOTED_REQ_IDS.add(reqId);
    const item = REQUESTS.find((x) => x.id === reqId);
    if (item) item.vote_count = nextCount;
    renderRequests();
  } catch (err) {
    await loadRequests();
  }
}

async function openRequestDetail(reqId) {
  const modal = document.getElementById("threadModal");
  const bodyEl = document.getElementById("threadModalBody");
  modal.classList.add("open");
  history.replaceState(null, "", `/?request=${encodeURIComponent(reqId)}`);
  bodyEl.innerHTML = `<div style="padding:24px;text-align:center;color:var(--muted);">Loading request...</div>`;

  try {
    const res = await fetch(`${DB_BASE}/cosplaydad_requests/${encodeURIComponent(reqId)}`);
    if (!res.ok) throw new Error("Not found");
    const r = fromFsDoc(await res.json());
    const voted = MY_VOTED_REQ_IDS.has(r.id);

    bodyEl.innerHTML = `
      <div class="modal-header">
        <div>
          <div class="tag-group" style="margin-bottom:8px;">
            <span class="pill pill-cat">${escapeHtml(r.request_type || "Model Request")}</span>
            ${requestStatusPill(r)}
          </div>
          <h2 style="margin:0;font-size:1.25rem;">${escapeHtml(r.title)}</h2>
          <div style="font-size:0.8rem;color:var(--muted);margin-top:4px;display:flex;gap:10px;align-items:center;flex-wrap:wrap;">
            <span>Requested by <b>${escapeHtml(r.author_name)}</b> • ${formatDate(r.created_at)}</span>
            <button class="btn btn-sm" style="padding:3px 9px;font-size:0.74rem;" onclick="copyShareLink('/?request=${encodeURIComponent(r.id)}')">🔗 Copy Link</button>
          </div>
        </div>
        <button class="close-btn" onclick="closeThreadModal()">✕</button>
      </div>

      <div class="post-body">
        ${formatRichText(r.body)}
        ${r.image_data ? `<div style="margin-top:12px;"><img src="${r.image_data}" class="attached-img" onclick="openLightbox(this.src)" alt="Reference sketch" /></div>` : ""}
      </div>

      ${
        r.official_note || r.makerworld_url
          ? `<div class="reply-card official" style="margin-top:14px;">
              <div style="margin-bottom:6px;"><span class="official-badge">🛡️ Official @CosplayDad3D Status</span></div>
              ${r.official_note ? `<div class="rich-text">${formatRichText(r.official_note)}</div>` : ""}
              ${r.makerworld_url ? `<div style="margin-top:10px;"><a class="btn btn-primary btn-sm" href="${escapeHtml(r.makerworld_url)}" target="_blank" rel="noopener">🟢 Download Model on MakerWorld</a></div>` : ""}
            </div>`
          : ""
      }

      <div style="display:flex;justify-content:space-between;align-items:center;margin-top:16px;flex-wrap:wrap;gap:10px;">
        <button class="btn ${voted ? "btn-primary" : ""}" onclick="toggleRequestVote(event, '${escapeHtml(r.id)}').then(()=>openRequestDetail('${escapeHtml(r.id)}'))">
          ▲ ${voted ? "Upvoted" : "Upvote This Request"} (${r.vote_count || 1})
        </button>
        <button class="btn" onclick="closeThreadModal()">Close</button>
      </div>
    `;
  } catch (err) {
    bodyEl.innerHTML = `<div style="padding:24px;text-align:center;color:#fca5a5;">Request not found.</div>`;
  }
}

/* ==================== BOOTSTRAP ==================== */
(async function initApp() {
  renderSeriesShowcase();
  renderCategoryPills();
  renderRequestTypePills();
  updateFitCalc(false);
  await Promise.all([loadDirectModels(), loadCatalog(), loadThreads()]);
  await applyUrlRoute();
})();
