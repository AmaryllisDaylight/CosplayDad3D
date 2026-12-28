/**
 * @CosplayDad3D + GrimDad First-Party SEO Telemetry Patch (`analytics_seo_patch.js`)
 * =================================================================================
 * Clean, minimal, cookieless, ZERO-PII helper designed to merge directly into
 * `pwa_public/analytics.js`.
 *
 * Privacy Guarantees:
 *   - ZERO cookies (`document.cookie` is never read or written).
 *   - ZERO localStorage PII (UTM / landing_path / search_engine live strictly in
 *     ephemeral `sessionStorage` + in-memory fallback and are discarded on tab close).
 *   - ZERO IP logging, ZERO user-email or personal-name capture.
 *
 * Firestore Schema Compatibility:
 *   - `extendedSchema: false` (default-safe): produces the EXACT 10 keys enforced by
 *     current `firestore.rules` (`hasOnly(['day','ts','event','path','target','source','device','vid','sid','is_new'])`),
 *     writing the 17-bucket canonical source into `source` and compact UTM/landing
 *     attribution into pageview `target` (<= 180 chars).
 *   - `extendedSchema: true` (after deploying companion `firestore_rules_seo_patch.rules`):
 *     also emits bounded top-level string fields `utm_source`, `utm_medium`,
 *     `utm_campaign`, `utm_content`, `landing_path`, `search_engine`.
 */
(function (root) {
  "use strict";

  const OWN_HOSTS = new Set(["cosplaydad3d.web.app", "cosplaydad3d.firebaseapp.com"]);

  const GOOGLE_DOMAIN_RE = /^(?:[a-z0-9-]+\.)*google\.(?:com|co\.[a-z]{2}|com\.[a-z]{2}|[a-z]{2,3})$/i;
  const GOOGLE_IMAGES_HOST_RE = /^(?:images|lens)\.google\.(?:com|co\.[a-z]{2}|com\.[a-z]{2}|[a-z]{2,3})$/i;
  const PINTEREST_DOMAIN_RE = /^(?:[a-z0-9-]+\.)*pinterest\.(?:com|co\.[a-z]{2}|com\.[a-z]{2}|[a-z]{2,3})$/i;
  const EMAIL_RE = /[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}/i;
  const IPV4_RE = /(?:\d{1,3}\.){3}\d{1,3}/;
  const LONG_DIGIT_RE = /\d{8,}/;

  const ANDROID_APP_MAP = {
    "com.google.android.googlequicksearchbox": "google_web",
    "com.google.android.apps.searchlite": "google_web",
    "com.google.ar.lens": "google_images",
    "com.reddit.frontpage": "reddit",
    "com.pinterest": "pinterest",
    "com.instagram.android": "instagram",
    "com.facebook.katana": "facebook",
    "com.facebook.lite": "facebook",
    "com.facebook.orca": "facebook",
    "com.google.android.youtube": "youtube",
    "com.zhiliaoapp.musically": "tiktok",
    "com.ss.android.ugc.trill": "tiktok",
    "com.microsoft.bing": "bing",
    "com.duckduckgo.mobile.android": "duckduckgo",
    "com.yahoo.mobile.client.android.search": "yahoo",
    "bbl.intl.bambulab.com": "makerworld",
    "com.bambulab.handy": "makerworld",
  };

  const UTM_ALIASES = {
    google: "google_web",
    google_web: "google_web",
    google_search: "google_web",
    googlesearch: "google_web",
    google_images: "google_images",
    googleimages: "google_images",
    google_img: "google_images",
    gimages: "google_images",
    google_lens: "google_images",
    bing: "bing",
    bing_search: "bing",
    duckduckgo: "duckduckgo",
    ddg: "duckduckgo",
    yahoo: "yahoo",
    yahoo_search: "yahoo",
    pinterest: "pinterest",
    pin: "pinterest",
    pinit: "pinterest",
    reddit: "reddit",
    redd: "reddit",
    makerworld: "makerworld",
    mw: "makerworld",
    bambulab: "makerworld",
    bambu: "makerworld",
    bambu_handy: "makerworld",
    yeggi: "yeggi_aggregator",
    yeggi_aggregator: "yeggi_aggregator",
    stlfinder: "stlfinder_aggregator",
    stlfinder_aggregator: "stlfinder_aggregator",
    thangs: "thangs_aggregator",
    thangs_aggregator: "thangs_aggregator",
    youtube: "youtube",
    yt: "youtube",
    "youtu.be": "youtube",
    instagram: "instagram",
    ig: "instagram",
    insta: "instagram",
    facebook: "facebook",
    fb: "facebook",
    meta: "facebook",
    tiktok: "tiktok",
    tt: "tiktok",
    direct: "direct",
    "(direct)": "direct",
    none: "direct",
    "(none)": "direct",
  };

  function hostMatches(host, domain) {
    const h = String(host || "").toLowerCase().replace(/\.+$/, "");
    const d = String(domain || "").toLowerCase().replace(/\.+$/, "");
    return h === d || h.endsWith("." + d);
  }

  function sanitizeParam(val, maxLen) {
    const raw = String(val || "").trim();
    if (!raw) return "";
    if (EMAIL_RE.test(raw) || IPV4_RE.test(raw) || LONG_DIGIT_RE.test(raw)) return "";
    const cleaned = raw
      .toLowerCase()
      .replace(/[\s/]+/g, "_")
      .replace(/[^a-z0-9._-]/g, "")
      .replace(/_{2,}/g, "_")
      .replace(/^[._-]+|[._-]+$/g, "");
    return cleaned.slice(0, maxLen || 48);
  }

  function canonicalizeLandingPath(rawPath) {
    let p = String(rawPath || "/").trim() || "/";
    try {
      if (p.includes("://") || p.startsWith("//")) {
        p = new URL(p.startsWith("//") ? "https:" + p : p).pathname || "/";
      } else {
        p = p.split("?")[0].split("#")[0] || "/";
      }
    } catch (_) {
      p = "/";
    }
    p = p.replace(/\/{2,}/g, "/");
    if (!p.startsWith("/")) p = "/" + p;
    const low = p.toLowerCase();
    if (low === "/index.html" || low === "/index.htm" || low === "/") return "/";
    if (low.endsWith("/index.html")) p = p.slice(0, -10);
    else if (low.endsWith("/index.htm")) p = p.slice(0, -9);

    const trimmed = p.replace(/\/+$/, "");
    const lastSeg = trimmed.split("/").pop() || "";
    if (lastSeg.includes(".")) return (trimmed || "/").slice(0, 120);
    return (p.endsWith("/") ? p : p + "/").slice(0, 120);
  }

  function classifyReferrer(referrerUrl) {
    const raw = String(referrerUrl || "").trim();
    if (!raw) return "direct";

    if (raw.toLowerCase().startsWith("android-app://")) {
      const pkg = raw.slice("android-app://".length).split("/")[0].trim().toLowerCase();
      if (ANDROID_APP_MAP[pkg]) return ANDROID_APP_MAP[pkg];
      if (pkg.includes("googlequicksearchbox")) return "google_web";
      if (pkg.includes("reddit")) return "reddit";
      if (pkg.includes("pinterest")) return "pinterest";
      if (pkg.includes("instagram")) return "instagram";
      if (pkg.includes("facebook")) return "facebook";
      if (pkg.includes("youtube")) return "youtube";
      if (pkg.includes("bambulab") || pkg.includes("makerworld")) return "makerworld";
      return "other_referral";
    }

    let candidate = raw;
    if (candidate.startsWith("//")) candidate = "https:" + candidate;
    else if (!candidate.includes("://")) {
      if (/^[a-z0-9.-]+\.[a-z]{2,}(?:[/:?#]|$)/i.test(candidate)) {
        candidate = "https://" + candidate;
      } else {
        return "direct";
      }
    }

    let parsed;
    try {
      parsed = new URL(candidate);
    } catch (_) {
      return "direct";
    }

    const host = (parsed.hostname || "").toLowerCase().replace(/\.+$/, "");
    if (!host) return "direct";
    const bareHost = host.replace(/^www\./, "");
    if (OWN_HOSTS.has(bareHost)) return "direct";

    if (GOOGLE_IMAGES_HOST_RE.test(host)) return "google_images";
    if (hostMatches(host, "cdn.ampproject.org")) return "google_web";
    if (GOOGLE_DOMAIN_RE.test(host)) {
      const pathLow = (parsed.pathname || "/").toLowerCase();
      const sp = parsed.searchParams;
      const tbm = (sp.get("tbm") || "").toLowerCase();
      const udm = (sp.get("udm") || "").toLowerCase();
      if (
        pathLow.startsWith("/imgres") ||
        pathLow.startsWith("/imghp") ||
        tbm === "isch" ||
        udm === "2" ||
        sp.has("imgurl")
      ) {
        return "google_images";
      }
      return "google_web";
    }

    if (hostMatches(host, "bing.com") || hostMatches(host, "bing.net")) return "bing";
    if (hostMatches(host, "duckduckgo.com") || hostMatches(host, "ddg.gg")) return "duckduckgo";
    if (hostMatches(host, "yahoo.com") || hostMatches(host, "yahoo.co.jp")) return "yahoo";

    if (
      hostMatches(host, "makerworld.com") ||
      hostMatches(host, "makerworld.com.cn") ||
      hostMatches(host, "bambulab.com")
    ) {
      return "makerworld";
    }
    if (hostMatches(host, "yeggi.com")) return "yeggi_aggregator";
    if (hostMatches(host, "stlfinder.com")) return "stlfinder_aggregator";
    if (hostMatches(host, "thangs.com")) return "thangs_aggregator";

    if (PINTEREST_DOMAIN_RE.test(host) || hostMatches(host, "pin.it")) return "pinterest";
    if (hostMatches(host, "reddit.com") || hostMatches(host, "redd.it")) return "reddit";
    if (hostMatches(host, "youtube.com") || hostMatches(host, "youtu.be")) return "youtube";
    if (hostMatches(host, "instagram.com") || hostMatches(host, "ig.me")) return "instagram";
    if (hostMatches(host, "facebook.com") || hostMatches(host, "fb.me") || hostMatches(host, "fb.com")) {
      return "facebook";
    }
    if (hostMatches(host, "tiktok.com")) return "tiktok";

    return "other_referral";
  }

  function classifyUtmSource(utmSource, utmMedium) {
    const src = String(utmSource || "").trim().toLowerCase();
    const med = String(utmMedium || "").trim().toLowerCase();
    if (!src) return null;

    const norm = src.replace(/[\s-]+/g, "_").replace(/[^a-z0-9_.()]/g, "");
    if (
      (norm === "google" || norm === "google_search" || norm === "googlesearch") &&
      /(image|img|isch|visual|lens)/i.test(med)
    ) {
      return "google_images";
    }
    if (Object.prototype.hasOwnProperty.call(UTM_ALIASES, norm)) {
      return UTM_ALIASES[norm];
    }
    if (src.includes(".")) {
      const refBucket = classifyReferrer(src);
      if (refBucket !== "direct") return refBucket;
    }
    if (norm.startsWith("reddit_")) return "reddit";
    if (norm.startsWith("pinterest_") || norm.startsWith("pin_")) return "pinterest";
    if (norm.startsWith("youtube_") || norm.startsWith("yt_")) return "youtube";
    if (norm.startsWith("instagram_") || norm.startsWith("ig_")) return "instagram";
    if (norm.startsWith("facebook_") || norm.startsWith("fb_")) return "facebook";
    if (norm.startsWith("tiktok_") || norm.startsWith("tt_")) return "tiktok";
    if (norm.startsWith("makerworld_") || norm.startsWith("mw_") || norm.startsWith("bambu_")) {
      return "makerworld";
    }
    if (norm.startsWith("yeggi")) return "yeggi_aggregator";
    if (norm.startsWith("stlfinder")) return "stlfinder_aggregator";
    if (norm.startsWith("thangs")) return "thangs_aggregator";
    if (norm.startsWith("google_image") || norm.startsWith("google_img")) return "google_images";
    if (norm.startsWith("google_")) return "google_web";
    if (norm.startsWith("bing_")) return "bing";
    if (norm.startsWith("duckduckgo_") || norm.startsWith("ddg_")) return "duckduckgo";
    if (norm.startsWith("yahoo_")) return "yahoo";
    return "other_referral";
  }

  function classifyInAppUa(userAgent) {
    const ua = String(userAgent || "");
    if (!ua) return null;
    if (/Instagram/i.test(ua)) return "instagram";
    if (/FBAN|FBAV|FB_IAB/i.test(ua)) return "facebook";
    if (/TikTok|BytedanceWebview|musical_ly/i.test(ua)) return "tiktok";
    if (/Reddit\//i.test(ua)) return "reddit";
    if (/Pinterest/i.test(ua)) return "pinterest";
    if (/BambuHandy/i.test(ua)) return "makerworld";
    return null;
  }

  function classifyTrafficSource(referrerUrl, utmSource, utmMedium, utmCampaign, userAgent) {
    const utmBucket = classifyUtmSource(utmSource, utmMedium);
    if (utmBucket) return utmBucket;
    if (referrerUrl && String(referrerUrl).trim()) {
      const refBucket = classifyReferrer(referrerUrl);
      if (refBucket !== "direct") return refBucket;
    }
    const uaBucket = classifyInAppUa(userAgent);
    if (uaBucket) return uaBucket;
    return "direct";
  }

  function safeSession(storage, op, key, val) {
    try {
      if (!storage) return null;
      if (op === "get") return storage.getItem(key);
      if (op === "set") {
        storage.setItem(key, val);
        return val;
      }
    } catch (_) {
      return null;
    }
    return null;
  }

  /**
   * Capture session-scoped SEO attribution (UTM + landing_path + search_engine).
   * Strictly uses ephemeral `sessionStorage` (zero cookies, zero localStorage PII).
   */
  function captureSessionSeoContext(opts) {
    const o = opts || {};
    const search = o.search !== undefined ? o.search : (typeof window !== "undefined" ? window.location.search : "");
    const pathname = o.pathname !== undefined ? o.pathname : (typeof window !== "undefined" ? window.location.pathname : "/");
    const referrer = o.referrer !== undefined ? o.referrer : (typeof document !== "undefined" ? document.referrer : "");
    const userAgent = o.userAgent !== undefined ? o.userAgent : (typeof navigator !== "undefined" ? navigator.userAgent : "");
    const sess = o.sessionStorage !== undefined ? o.sessionStorage : (typeof window !== "undefined" ? window.sessionStorage : null);

    const sp = new URLSearchParams(search || "");
    const rawUtmSource = sp.get("utm_source") || sp.get("ref") || "";
    const utm_source = sanitizeParam(rawUtmSource, 48);
    const utm_medium = sanitizeParam(sp.get("utm_medium") || "", 32);
    const utm_campaign = sanitizeParam(sp.get("utm_campaign") || "", 64);
    const utm_content = sanitizeParam(sp.get("utm_content") || "", 48);

    const currentCanonPath = canonicalizeLandingPath(pathname);
    let landing_path = safeSession(sess, "get", "cd3d_lp");
    if (!landing_path) {
      landing_path = currentCanonPath;
      safeSession(sess, "set", "cd3d_lp", landing_path);
    }

    const prevSource = safeSession(sess, "get", "cd3d_se");
    let search_engine = classifyTrafficSource(referrer, utm_source, utm_medium, utm_campaign, userAgent);
    if (search_engine === "direct" && prevSource) {
      search_engine = prevSource;
    } else if (search_engine !== "direct") {
      safeSession(sess, "set", "cd3d_se", search_engine);
    }

    const hasNewUtm = Boolean(utm_source || utm_campaign);
    let finalUtmSource;
    let finalUtmMedium;
    let finalUtmCampaign;
    let finalUtmContent;

    if (hasNewUtm) {
      // Fresh campaign landing replaces any prior session UTM set to prevent cross-contamination
      finalUtmSource = utm_source;
      finalUtmMedium = utm_medium;
      finalUtmCampaign = utm_campaign;
      finalUtmContent = utm_content;
      safeSession(sess, "set", "cd3d_utm_s", finalUtmSource);
      safeSession(sess, "set", "cd3d_utm_m", finalUtmMedium);
      safeSession(sess, "set", "cd3d_utm_c", finalUtmCampaign);
      safeSession(sess, "set", "cd3d_utm_ct", finalUtmContent);
    } else {
      finalUtmSource = safeSession(sess, "get", "cd3d_utm_s") || "";
      finalUtmMedium = safeSession(sess, "get", "cd3d_utm_m") || "";
      finalUtmCampaign = safeSession(sess, "get", "cd3d_utm_c") || "";
      finalUtmContent = safeSession(sess, "get", "cd3d_utm_ct") || "";
    }

    return {
      source: search_engine,
      search_engine,
      landing_path,
      utm_source: finalUtmSource,
      utm_medium: finalUtmMedium,
      utm_campaign: finalUtmCampaign,
      utm_content: finalUtmContent,
    };
  }

  /**
   * Merge SEO attribution into the existing Firestore event fields object.
   *
   * - `extendedSchema === false` (default): 100% compatible with current `firestore.rules`
   *   `hasOnly(['day','ts','event','path','target','source','device','vid','sid','is_new'])`.
   * - `extendedSchema === true`: also emits explicit bounded string fields for v2 rules.
   */
  function enrichFirestoreFields(baseFields, seoCtx, opts) {
    const o = opts || {};
    const extended = Boolean(o.extendedSchema);
    const fields = Object.assign({}, baseFields);
    const evName = fields.event && fields.event.stringValue ? fields.event.stringValue : "";
    const existingTarget = fields.target && fields.target.stringValue ? fields.target.stringValue : "";

    fields.source = { stringValue: String(seoCtx.search_engine || "direct").slice(0, 64) };

    if (extended) {
      if (seoCtx.utm_source) fields.utm_source = { stringValue: seoCtx.utm_source.slice(0, 48) };
      if (seoCtx.utm_medium) fields.utm_medium = { stringValue: seoCtx.utm_medium.slice(0, 32) };
      if (seoCtx.utm_campaign) fields.utm_campaign = { stringValue: seoCtx.utm_campaign.slice(0, 64) };
      if (seoCtx.utm_content) fields.utm_content = { stringValue: seoCtx.utm_content.slice(0, 48) };
      if (seoCtx.landing_path) fields.landing_path = { stringValue: seoCtx.landing_path.slice(0, 120) };
      if (seoCtx.search_engine) fields.search_engine = { stringValue: seoCtx.search_engine.slice(0, 32) };
    } else if (evName === "pageview") {
      // Assemble whole key=value segments without ever slicing a token mid-value (>180 chars)
      const candidates = [];
      if (existingTarget) candidates.push(existingTarget);
      if (seoCtx.utm_source) candidates.push("utm_s=" + seoCtx.utm_source);
      if (seoCtx.utm_medium) candidates.push("utm_m=" + seoCtx.utm_medium);
      if (seoCtx.utm_campaign) candidates.push("utm_c=" + seoCtx.utm_campaign);
      if (seoCtx.utm_content) candidates.push("utm_ct=" + seoCtx.utm_content);
      if (seoCtx.landing_path && seoCtx.landing_path !== "/") {
        candidates.push("lp=" + seoCtx.landing_path);
      }
      let out = "";
      for (const seg of candidates) {
        const next = out ? out + "&" + seg : seg;
        if (next.length <= 180) {
          out = next;
        } else if (!out) {
          out = seg.slice(0, 180);
          break;
        }
      }
      fields.target = { stringValue: out };
    }

    return fields;
  }

  const api = {
    classifyTrafficSource,
    classifyReferrer,
    classifyUtmSource,
    canonicalizeLandingPath,
    sanitizeParam,
    captureSessionSeoContext,
    enrichFirestoreFields,
  };

  if (typeof module !== "undefined" && module.exports) {
    module.exports = api;
  }
  if (root && typeof root === "object") {
    root.CD3DSeoTelemetry = api;
  }
})(typeof window !== "undefined" ? window : globalThis);

// --- Merged pwa_public/analytics.js (SEO-upgraded) ---
/**
 * @CosplayDad3D First-Party Cookieless Web Analytics
 * =================================================
 * Privacy-first, zero-PII, zero-cookie telemetry for `https://cosplaydad3d.web.app`.
 * Writes compact immutable event records to Firestore (`cosplaydad_analytics_events`)
 * for instant terminal reporting via `cd3d analytics`.
 *
 * Owner opt-out: visit `https://cosplaydad3d.web.app/?notrack=1` once per browser
 * (re-enable with `/?notrack=0`).
 */
(function () {
  "use strict";

  const PROJECT_ID = "myairotica";
  const ENDPOINT = `https://firestore.googleapis.com/v1/projects/${PROJECT_ID}/databases/(default)/documents/cosplaydad_analytics_events`;

  const ALLOWED_EVENTS = new Set([
    "pageview",
    "click_mw",
    "open_pdf",
    "download",
    "tab_view",
    "calc_use",
    "thread_open",
    "model_find",
    "forge_action",
  ]);

  const BOT_RE =
    /bot|crawl|spider|slurp|bingpreview|facebookexternalhit|whatsapp|telegrambot|discordbot|lighthouse|pagespeed|headless|puppeteer|playwright|selenium|curl|wget|python-requests|go-http-client|gtmetrix|pingdom|uptimerobot/i;

  const SESSION_TTL_MS = 30 * 60 * 1000;
  const recentEvents = new Map();
  let memVid = "";
  let memSid = "";

  function safeStorage(kind, op, key, val) {
    try {
      const store = kind === "session" ? window.sessionStorage : window.localStorage;
      if (!store) return null;
      if (op === "get") return store.getItem(key);
      if (op === "set") {
        store.setItem(key, val);
        return val;
      }
      if (op === "del") {
        store.removeItem(key);
        return null;
      }
    } catch (_) {
      return null;
    }
    return null;
  }

  function randomHex(len) {
    try {
      const bytes = new Uint8Array(Math.ceil(len / 2));
      crypto.getRandomValues(bytes);
      return Array.from(bytes, (b) => b.toString(16).padStart(2, "0"))
        .join("")
        .slice(0, len);
    } catch (_) {
      let out = "";
      while (out.length < len) {
        out += Math.floor(Math.random() * 16).toString(16);
      }
      return out.slice(0, len);
    }
  }

  function flashNotice(msg) {
    try {
      const existing = document.getElementById("toast") || document.getElementById("forgeToast");
      if (existing) {
        existing.textContent = msg;
        existing.hidden = false;
        existing.style.display = "block";
        setTimeout(() => {
          existing.style.display = "none";
          existing.hidden = true;
        }, 3500);
        return;
      }
      const el = document.createElement("div");
      el.textContent = msg;
      el.style.cssText =
        "position:fixed;bottom:16px;left:50%;transform:translateX(-50%);background:#0f172a;color:#e2e8f0;border:1px solid #334155;padding:9px 16px;border-radius:10px;font:600 13px/1.3 system-ui,sans-serif;z-index:99999;box-shadow:0 8px 24px rgba(0,0,0,.45)";
      document.body.appendChild(el);
      setTimeout(() => el.remove(), 3500);
    } catch (_) {}
  }

  // Handle ?notrack=1 / ?notrack=0 owner toggle
  const params = new URLSearchParams(window.location.search || "");
  const notrackParam = params.get("notrack");
  if (notrackParam === "1" || notrackParam === "true") {
    safeStorage("local", "set", "cd3d_notrack", "1");
    if (document.readyState === "loading") {
      document.addEventListener("DOMContentLoaded", () =>
        flashNotice("Analytics paused on this browser (?notrack=0 to resume)")
      );
    } else {
      flashNotice("Analytics paused on this browser (?notrack=0 to resume)");
    }
  } else if (notrackParam === "0" || notrackParam === "false") {
    safeStorage("local", "del", "cd3d_notrack");
    if (document.readyState === "loading") {
      document.addEventListener("DOMContentLoaded", () =>
        flashNotice("Analytics resumed on this browser")
      );
    } else {
      flashNotice("Analytics resumed on this browser");
    }
  }

  function isTrackingAllowed() {
    const debug = params.get("debug_analytics") === "1";
    if (!debug) {
      if (safeStorage("local", "get", "cd3d_notrack") === "1") return false;
      const proto = window.location.protocol || "";
      const host = (window.location.hostname || "").toLowerCase();
      if (proto === "file:" || !host || host === "localhost" || host === "127.0.0.1" || host === "0.0.0.0") {
        return false;
      }
      const ua = navigator.userAgent || "";
      if (navigator.webdriver || !ua || BOT_RE.test(ua)) return false;
    }
    return true;
  }

  function getVisitorInfo() {
    let vid = safeStorage("local", "get", "cd3d_vid");
    let isNew = false;
    if (!vid || vid.length < 6 || vid.length > 24) {
      vid = memVid || "v_" + randomHex(10);
      memVid = vid;
      safeStorage("local", "set", "cd3d_vid", vid);
      isNew = true;
    } else if (safeStorage("local", "get", "cd3d_seen") !== "1") {
      isNew = true;
    }
    return { vid: vid.slice(0, 24), isNew };
  }

  function markVisitorSeen() {
    safeStorage("local", "set", "cd3d_seen", "1");
  }

  function getSessionId() {
    const now = Date.now();
    const lastTs = parseInt(safeStorage("session", "get", "cd3d_sid_ts") || "0", 10);
    let sid = safeStorage("session", "get", "cd3d_sid");
    if (!sid || sid.length < 6 || sid.length > 24 || !lastTs || now - lastTs > SESSION_TTL_MS) {
      sid = memSid || "s_" + randomHex(10);
      memSid = sid;
      safeStorage("session", "set", "cd3d_sid", sid);
    }
    safeStorage("session", "set", "cd3d_sid_ts", String(now));
    return sid.slice(0, 24);
  }

  function detectDevice() {
    const ua = navigator.userAgent || "";
    const w = window.innerWidth || screen.width || 1280;
    if (/iPad|Tablet|PlayBook|Silk/i.test(ua) || (/Android/i.test(ua) && !/Mobile/i.test(ua))) {
      return "tablet";
    }
    if (/Mobi|iPhone|iPod|Android.*Mobile|Windows Phone/i.test(ua) || w <= 768) {
      return "mobile";
    }
    return "desktop";
  }

  function normalizeSource() {
    const rawUtm = (params.get("utm_source") || params.get("ref") || "").trim().toLowerCase();
    if (rawUtm) {
      const cleaned = rawUtm.replace(/[^a-z0-9._-]/g, "").slice(0, 48);
      if (cleaned) {
        safeStorage("session", "set", "cd3d_src", cleaned);
        return cleaned;
      }
    }

    const ref = document.referrer || "";
    if (ref) {
      try {
        const refHost = new URL(ref).hostname.toLowerCase().replace(/^www\./, "");
        const ownHost = (window.location.hostname || "").toLowerCase().replace(/^www\./, "");
        if (refHost === ownHost || refHost === "cosplaydad3d.web.app" || refHost === "cosplaydad3d.firebaseapp.com") {
          return safeStorage("session", "get", "cd3d_src") || "internal";
        }
        let mapped = refHost;
        if (refHost.includes("instagram.com") || refHost === "ig.me") mapped = "instagram";
        else if (refHost.includes("makerworld.com") || refHost.includes("bambulab.com")) mapped = "makerworld";
        else if (refHost.includes("facebook.com") || refHost === "fb.me" || refHost === "fb.com") mapped = "facebook";
        else if (refHost.includes("reddit.com") || refHost === "redd.it") mapped = "reddit";
        else if (refHost.includes("youtube.com") || refHost === "youtu.be") mapped = "youtube";
        else if (refHost.includes("tiktok.com")) mapped = "tiktok";
        else if (refHost.includes("google.")) mapped = "google";
        else if (refHost.includes("bing.com") || refHost.includes("duckduckgo.com")) mapped = "search";
        else if (refHost === "t.co" || refHost.includes("twitter.com") || refHost === "x.com") mapped = "x";
        else if (refHost.includes("pinterest.")) mapped = "pinterest";
        else if (refHost.includes("cults3d.com")) mapped = "cults3d";

        const cleanMapped = mapped.replace(/[^a-z0-9._-]/g, "").slice(0, 64) || "referral";
        safeStorage("session", "set", "cd3d_src", cleanMapped);
        return cleanMapped;
      } catch (_) {}
    }

    const prevSrc = safeStorage("session", "get", "cd3d_src");
    if (prevSrc) return prevSrc;

    // Fallback: detect social in-app browsers (they frequently strip document.referrer)
    const ua = navigator.userAgent || "";
    let appSrc = "";
    if (/Instagram/i.test(ua)) appSrc = "instagram";
    else if (/FBAN|FBAV|FB_IAB/i.test(ua)) appSrc = "facebook";
    else if (/TikTok|BytedanceWebview|musical_ly/i.test(ua)) appSrc = "tiktok";
    else if (/Reddit\//i.test(ua)) appSrc = "reddit";
    if (appSrc) {
      safeStorage("session", "set", "cd3d_src", appSrc);
      return appSrc;
    }

    return "direct";
  }

  function normalizePath() {
    let p = window.location.pathname || "/";
    if (p === "/index.html") p = "/";
    if (p.length > 1 && p.endsWith("/")) p = p.slice(0, -1);
    return p.slice(0, 120) || "/";
  }

  function getLandingTarget() {
    const keys = ["model", "tab", "tool", "thread", "request", "ask"];
    const parts = [];
    for (const k of keys) {
      const v = params.get(k);
      if (v) parts.push(`${k}=${v.trim().slice(0, 60)}`);
    }
    return parts.join("&").slice(0, 180);
  }

  function sendEvent(eventName, target = "", opts = {}) {
    if (!isTrackingAllowed()) return;
    if (!ALLOWED_EVENTS.has(eventName)) return;

    const cleanTarget = String(target || "").trim().slice(0, 180);
    const dedupeKey = `${eventName}|${cleanTarget}`;
    const nowMs = Date.now();
    const prevMs = recentEvents.get(dedupeKey) || 0;
    if (!opts.skipDedupe && nowMs - prevMs < 3000) return;
    recentEvents.set(dedupeKey, nowMs);

    const { vid, isNew } = getVisitorInfo();
    const sid = getSessionId();
    const nowIso = new Date(nowMs).toISOString();
    const day = nowIso.slice(0, 10);
    const path = normalizePath();
    const source = normalizeSource();
    const device = detectDevice();
    const isNewFlag = eventName === "pageview" ? isNew : false;
    if (eventName === "pageview") markVisitorSeen();

    const baseFields = {
      day: { stringValue: day },
      ts: { stringValue: nowIso },
      event: { stringValue: eventName },
      path: { stringValue: path },
      target: { stringValue: cleanTarget },
      source: { stringValue: source },
      device: { stringValue: device },
      vid: { stringValue: vid },
      sid: { stringValue: sid },
      is_new: { booleanValue: isNewFlag },
    };
    const seoApi = window.CD3DSeoTelemetry;
    const finalFields = seoApi
      ? seoApi.enrichFirestoreFields(baseFields, seoApi.captureSessionSeoContext(), {
          extendedSchema: false,
        })
      : baseFields;
    const body = JSON.stringify({ fields: finalFields });

    try {
      fetch(ENDPOINT, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body,
        keepalive: true,
      }).catch(() => {});
    } catch (_) {}
  }

  // Expose safe global hook for app.js & forge.js
  window.cd3dTrack = function (eventName, target) {
    sendEvent(eventName, target);
  };

  // Automatic pageview on load
  sendEvent("pageview", getLandingTarget(), { skipDedupe: true });

  // Automatic outbound MakerWorld + PDF guide + file download click tracking
  document.addEventListener(
    "click",
    function (ev) {
      const a = ev.target && ev.target.closest ? ev.target.closest("a[href]") : null;
      if (!a) return;
      const rawHref = (a.getAttribute("href") || "").trim();
      if (!rawHref || rawHref.startsWith("#") || rawHref.startsWith("javascript:")) return;

      let url;
      try {
        url = new URL(rawHref, window.location.origin);
      } catch (_) {
        return;
      }

      const host = url.hostname.toLowerCase();
      const pathname = url.pathname || "";

      if (host.includes("makerworld.com")) {
        const dataModel = (a.getAttribute("data-model") || "").trim();
        let label = dataModel;
        if (!label) {
          const m = pathname.match(/\/models\/([^/?#]+)/i);
          if (m && m[1]) label = m[1];
          else if (pathname.toLowerCase().includes("@cosplaydad3d")) label = "profile:@CosplayDad3D";
          else label = pathname || "makerworld";
        }
        sendEvent("click_mw", label);
        return;
      }

      if (pathname.toLowerCase().endsWith(".pdf") || pathname.includes("/files/guides/")) {
        const fname = pathname.split("/").filter(Boolean).pop() || pathname;
        sendEvent("open_pdf", decodeURIComponent(fname));
        return;
      }

      if (pathname.includes("/files/dl/")) {
        const fname = pathname.split("/").filter(Boolean).pop() || pathname;
        sendEvent("download", decodeURIComponent(fname));
      }
    },
    true
  );
})();
