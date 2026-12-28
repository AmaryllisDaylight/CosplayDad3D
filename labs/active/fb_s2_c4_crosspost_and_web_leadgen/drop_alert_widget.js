/**
 * @CosplayDad3D & GrimDad Zero-Cookie Drop Alert Widget (`drop_alert_widget.js`)
 * ==============================================================================
 * Privacy-first, zero-cookie, GDPR-compliant email drop alert capture backed by
 * write-only Firestore collection `drop_subscribers` (public create validated,
 * public read/list/update/delete strictly forbidden).
 *
 * Privacy Guarantees:
 *   - ZERO cookies (never reads or writes browser cookies).
 *   - ZERO localStorage PII (subscriber email is NEVER stored in localStorage
 *     or sessionStorage).
 *   - Write-only auto-ID Firestore POST prevents both scraping and 409 email
 *     enumeration probing.
 *   - Integrates seamlessly with `window.CD3DSeoTelemetry` (`pwa_public/analytics.js`)
 *     plus built-in Printables & Thangs UTM/referrer capture.
 */
(function (root) {
  "use strict";

  const PROJECT_ID = "myairotica";
  const COLLECTION = "drop_subscribers";
  const DEFAULT_ENDPOINT =
    "https://firestore.googleapis.com/v1/projects/" +
    PROJECT_ID +
    "/databases/(default)/documents/" +
    COLLECTION;

  const CONSENT_VERSION = "gdpr_v1_2026_12";

  const ALLOWED_TRACKS = Object.freeze([
    "cosplay_props_armor",
    "grimdad_tabletop_minis",
    "kinetic_mechanical",
  ]);
  const ALLOWED_TRACK_SET = new Set(ALLOWED_TRACKS);

  const EMAIL_RE = /^[a-z0-9._%+\-]+@[a-z0-9.\-]+\.[a-z]{2,24}$/;
  const PII_RE = /[a-z0-9._%+\-]+@[a-z0-9.\-]+\.[a-z]{2,}/i;
  const IPV4_RE = /(?:\d{1,3}\.){3}\d{1,3}/;
  const LONG_DIGIT_RE = /\d{8,}/;

  const CROSSPOST_SOURCE_ALIASES = {
    printables: "printables",
    printables_com: "printables",
    prusa: "printables",
    thangs: "thangs",
    thangs_com: "thangs",
    thangs_aggregator: "thangs",
    makerworld: "makerworld",
    mw: "makerworld",
    instagram: "instagram",
    ig: "instagram",
    reddit: "reddit",
    pinterest: "pinterest",
    youtube: "youtube",
    facebook: "facebook",
    tiktok: "tiktok",
    google: "google_web",
    google_web: "google_web",
    google_images: "google_images",
    direct: "direct",
  };

  function normalizeEmail(raw) {
    return String(raw || "").trim().toLowerCase();
  }

  function isValidEmail(email) {
    const e = normalizeEmail(email);
    if (e.length < 5 || e.length > 160) return false;
    if (e.includes("..")) return false;
    return EMAIL_RE.test(e);
  }

  function sanitizeTracks(rawTracks) {
    if (!Array.isArray(rawTracks)) return [];
    const out = [];
    const seen = new Set();
    for (const item of rawTracks) {
      const k = String(item || "").trim().toLowerCase();
      if (ALLOWED_TRACK_SET.has(k) && !seen.has(k)) {
        seen.add(k);
        out.push(k);
      }
    }
    return out;
  }

  function sanitizeUtmParam(val, maxLen) {
    const raw = String(val || "").trim();
    if (!raw) return "";
    if (PII_RE.test(raw) || IPV4_RE.test(raw) || LONG_DIGIT_RE.test(raw)) return "";
    return raw
      .toLowerCase()
      .replace(/[\s/]+/g, "_")
      .replace(/[^a-z0-9._-]/g, "")
      .replace(/_{2,}/g, "_")
      .replace(/^[._-]+|[._-]+$/g, "")
      .slice(0, maxLen || 48);
  }

  function sanitizePath(rawPath) {
    let p = String(rawPath || "/").trim() || "/";
    p = p.split("?")[0].split("#")[0] || "/";
    p = p.replace(/\/{2,}/g, "/");
    if (!p.startsWith("/")) p = "/" + p;
    if (p.toLowerCase() === "/index.html") p = "/";
    return p.slice(0, 120);
  }

  function classifyCrosspostSource(utmSource, referrerUrl, seoSource) {
    const srcNorm = sanitizeUtmParam(utmSource, 48);
    if (srcNorm) {
      if (Object.prototype.hasOwnProperty.call(CROSSPOST_SOURCE_ALIASES, srcNorm)) {
        return CROSSPOST_SOURCE_ALIASES[srcNorm];
      }
      if (srcNorm.startsWith("printables")) return "printables";
      if (srcNorm.startsWith("thangs")) return "thangs";
      if (srcNorm.startsWith("makerworld") || srcNorm.startsWith("mw_")) return "makerworld";
    }
    const ref = String(referrerUrl || "").trim().toLowerCase();
    if (ref) {
      try {
        const host = new URL(ref.includes("://") ? ref : "https://" + ref).hostname.replace(/^www\./, "");
        if (host === "printables.com" || host.endsWith(".printables.com")) return "printables";
        if (host === "thangs.com" || host.endsWith(".thangs.com")) return "thangs";
        if (host === "makerworld.com" || host.endsWith(".makerworld.com")) return "makerworld";
        if (host === "instagram.com" || host === "ig.me") return "instagram";
        if (host === "reddit.com" || host === "redd.it" || host.endsWith(".reddit.com")) return "reddit";
        if (host.includes("pinterest.") || host === "pin.it") return "pinterest";
        if (host.includes("google.")) return "google_web";
      } catch (_) {
        // Ignore malformed referrer URLs safely
      }
    }
    const seoClean = sanitizeUtmParam(seoSource, 32);
    if (seoClean && Object.prototype.hasOwnProperty.call(CROSSPOST_SOURCE_ALIASES, seoClean)) {
      return CROSSPOST_SOURCE_ALIASES[seoClean];
    }
    return seoClean || "direct";
  }

  /**
   * Capture zero-cookie UTM & landing attribution.
   * Prefers `window.CD3DSeoTelemetry.captureSessionSeoContext()` when present,
   * while cleanly recognizing `printables` and `thangs` cross-post traffic.
   */
  function captureAttribution(opts) {
    const o = opts || {};
    const search =
      o.search !== undefined
        ? o.search
        : typeof window !== "undefined" && window.location
        ? window.location.search
        : "";
    const pathname =
      o.pathname !== undefined
        ? o.pathname
        : typeof window !== "undefined" && window.location
        ? window.location.pathname
        : "/";
    const referrer =
      o.referrer !== undefined
        ? o.referrer
        : typeof document !== "undefined"
        ? document.referrer
        : "";

    let seoCtx = null;
    if (o.seoTelemetry && typeof o.seoTelemetry.captureSessionSeoContext === "function") {
      seoCtx = o.seoTelemetry.captureSessionSeoContext({ search, pathname, referrer });
    } else if (
      typeof window !== "undefined" &&
      window.CD3DSeoTelemetry &&
      typeof window.CD3DSeoTelemetry.captureSessionSeoContext === "function"
    ) {
      seoCtx = window.CD3DSeoTelemetry.captureSessionSeoContext({ search, pathname, referrer });
    }

    const sp = new URLSearchParams(search || "");
    const utm_source = sanitizeUtmParam(
      sp.get("utm_source") || sp.get("ref") || (seoCtx && seoCtx.utm_source) || "",
      48
    );
    const utm_medium = sanitizeUtmParam(
      sp.get("utm_medium") || (seoCtx && seoCtx.utm_medium) || "",
      32
    );
    const utm_campaign = sanitizeUtmParam(
      sp.get("utm_campaign") || (seoCtx && seoCtx.utm_campaign) || "",
      64
    );
    const utm_content = sanitizeUtmParam(
      sp.get("utm_content") || (seoCtx && seoCtx.utm_content) || "",
      48
    );
    const page_path = sanitizePath(pathname);
    const landing_path = sanitizePath((seoCtx && seoCtx.landing_path) || page_path);
    const source_bucket = classifyCrosspostSource(
      utm_source,
      referrer,
      seoCtx && seoCtx.search_engine
    ).slice(0, 32);

    return {
      page_path,
      landing_path,
      utm_source,
      utm_medium,
      utm_campaign,
      utm_content,
      source_bucket,
    };
  }

  /**
   * Build the exact Firestore REST API document payload validated by
   * `firestore_rules_leadgen_patch.rules` (`drop_subscribers/{subId}`).
   */
  function buildSubscriberPayload(input, nowDate) {
    const email = normalizeEmail(input && input.email);
    const tracks = sanitizeTracks(input && input.tracks);
    const consent = Boolean(input && input.consent);
    const honeypot = String((input && input.honeypot) || "").trim();

    if (honeypot) {
      return { ok: false, silentDrop: true, error: "bot_detected" };
    }
    if (!isValidEmail(email)) {
      return { ok: false, silentDrop: false, error: "Please enter a valid email address." };
    }
    if (tracks.length < 1) {
      return { ok: false, silentDrop: false, error: "Please select at least one release track." };
    }
    if (!consent) {
      return {
        ok: false,
        silentDrop: false,
        error: "Please check the consent box to receive free 3D model drop alerts.",
      };
    }

    const now = nowDate instanceof Date ? nowDate : new Date();
    const iso = now.toISOString();
    const day = iso.slice(0, 10);
    const attr = input.attribution || captureAttribution();

    const fields = {
      email: { stringValue: email },
      tracks: {
        arrayValue: {
          values: tracks.map((t) => ({ stringValue: t })),
        },
      },
      consent: { booleanValue: true },
      consent_version: { stringValue: CONSENT_VERSION },
      zero_cookie_ack: { booleanValue: true },
      status: { stringValue: "active" },
      day: { stringValue: day },
      created_at: { stringValue: iso },
      page_path: { stringValue: sanitizePath(attr.page_path || "/") },
    };

    if (attr.utm_source) fields.utm_source = { stringValue: sanitizeUtmParam(attr.utm_source, 48) };
    if (attr.utm_medium) fields.utm_medium = { stringValue: sanitizeUtmParam(attr.utm_medium, 32) };
    if (attr.utm_campaign) fields.utm_campaign = { stringValue: sanitizeUtmParam(attr.utm_campaign, 64) };
    if (attr.utm_content) fields.utm_content = { stringValue: sanitizeUtmParam(attr.utm_content, 48) };
    if (attr.landing_path) fields.landing_path = { stringValue: sanitizePath(attr.landing_path) };
    if (attr.source_bucket) fields.source_bucket = { stringValue: sanitizeUtmParam(attr.source_bucket, 32) };

    return {
      ok: true,
      silentDrop: false,
      tracks,
      payload: { fields },
    };
  }

  async function submitSubscription(input, opts) {
    const o = opts || {};
    const built = buildSubscriberPayload(input, o.now);
    if (!built.ok) {
      return built;
    }

    const fetchFn = o.fetch || (typeof fetch === "function" ? fetch : null);
    const endpoint = o.endpoint || DEFAULT_ENDPOINT;
    if (!fetchFn) {
      return { ok: false, silentDrop: false, error: "Network client unavailable." };
    }

    try {
      const resp = await fetchFn(endpoint, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(built.payload),
      });
      if (!resp || !resp.ok) {
        return {
          ok: false,
          silentDrop: false,
          status: resp ? resp.status : 0,
          error: "Could not save your alert right now. Please try again in a moment.",
        };
      }
      return {
        ok: true,
        silentDrop: false,
        status: resp.status,
        tracks: built.tracks,
        message: "You're on the free drop list! Zero cookies set — watch your inbox for the next release.",
      };
    } catch (_) {
      return {
        ok: false,
        silentDrop: false,
        error: "Network error — please check your connection and try again.",
      };
    }
  }

  function setStatus(el, msg, kind) {
    if (!el) return;
    el.textContent = msg || "";
    el.classList.remove("is-visible", "is-ok", "is-err");
    if (msg) {
      el.classList.add("is-visible");
      el.classList.add(kind === "ok" ? "is-ok" : "is-err");
    }
  }

  function initDropAlertWidget(containerOrDoc, opts) {
    const o = opts || {};
    const rootEl = containerOrDoc || (typeof document !== "undefined" ? document : null);
    if (!rootEl || typeof rootEl.querySelector !== "function") return null;

    const form = rootEl.querySelector("#cd3dDropAlertForm");
    if (!form || form.dataset.cd3dInit === "1") return form;
    form.dataset.cd3dInit = "1";

    const emailEl = form.querySelector("#cd3dDropEmail");
    const consentEl = form.querySelector("#cd3dDropConsent");
    const hpEl = form.querySelector("#cd3dDropWebsite");
    const submitBtn = form.querySelector("#cd3dDropSubmitBtn");
    const statusEl = form.querySelector("#cd3dDropStatus");

    form.addEventListener("submit", async function (ev) {
      ev.preventDefault();
      const checkedTracks = Array.from(form.querySelectorAll('input[name="tracks"]:checked')).map(
        (cb) => cb.value
      );
      const attribution = captureAttribution(o.attributionOpts);

      if (submitBtn) submitBtn.disabled = true;
      setStatus(statusEl, "", "");

      const res = await submitSubscription(
        {
          email: emailEl ? emailEl.value : "",
          tracks: checkedTracks,
          consent: consentEl ? consentEl.checked : false,
          honeypot: hpEl ? hpEl.value : "",
          attribution,
        },
        o
      );

      if (submitBtn) submitBtn.disabled = false;

      if (res.silentDrop) {
        // Pretend success for bot honeypot without writing to Firestore
        setStatus(statusEl, "You're on the free drop list!", "ok");
        form.reset();
        return;
      }

      if (!res.ok) {
        setStatus(statusEl, res.error || "Please check your details and try again.", "err");
        if (emailEl && res.error && res.error.toLowerCase().includes("email")) {
          emailEl.setAttribute("aria-invalid", "true");
          if (typeof emailEl.focus === "function") emailEl.focus();
        }
        return;
      }

      if (emailEl) emailEl.removeAttribute("aria-invalid");
      setStatus(statusEl, res.message, "ok");
      if (emailEl) emailEl.value = "";
      if (consentEl) consentEl.checked = false;

      // Ephemeral non-PII UX flag only (never stores email, zero cookies)
      try {
        if (typeof window !== "undefined" && window.sessionStorage) {
          window.sessionStorage.setItem("cd3d_drop_sub_ok", "1");
        }
      } catch (_) {}
    });

    return form;
  }

  // Auto-initialize in browser DOM
  if (typeof document !== "undefined") {
    if (document.readyState === "loading") {
      document.addEventListener("DOMContentLoaded", function () {
        initDropAlertWidget(document);
      });
    } else {
      initDropAlertWidget(document);
    }
  }

  const api = {
    PROJECT_ID,
    COLLECTION,
    DEFAULT_ENDPOINT,
    CONSENT_VERSION,
    ALLOWED_TRACKS,
    normalizeEmail,
    isValidEmail,
    sanitizeTracks,
    sanitizeUtmParam,
    sanitizePath,
    classifyCrosspostSource,
    captureAttribution,
    buildSubscriberPayload,
    submitSubscription,
    initDropAlertWidget,
  };

  if (typeof module !== "undefined" && module.exports) {
    module.exports = api;
  }
  if (root && typeof root === "object") {
    root.CD3DDropAlert = api;
  }
})(typeof window !== "undefined" ? window : globalThis);
