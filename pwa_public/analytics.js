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

    const body = JSON.stringify({
      fields: {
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
      },
    });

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
