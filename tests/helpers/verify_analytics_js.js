#!/usr/bin/env node
/**
 * Node.js Verification Harness for `analytics_seo_patch.js`
 * =========================================================
 * Modes:
 *   node verify_analytics_js.js --vectors <vectors.json>
 *   node verify_analytics_js.js --runtime-checks
 *   node verify_analytics_js.js --merged-test <merged_analytics.js>
 *
 * Strictly zero external dependencies; runs on stock Node.js.
 */
"use strict";

const fs = require("fs");
const path = require("path");
const vm = require("vm");

const patchCandidates = [
  path.join(__dirname, "analytics_seo_patch.js"),
  path.resolve(__dirname, "..", "..", "cosplaydad", "seo", "analytics_seo_patch.js"),
];
const patchPath = patchCandidates.find((p) => fs.existsSync(p)) || patchCandidates[0];
const seo = require(patchPath);

function makeMemoryStorage() {
  const map = new Map();
  return {
    _map: map,
    getItem(k) {
      return map.has(k) ? map.get(k) : null;
    },
    setItem(k, v) {
      map.set(String(k), String(v));
    },
    removeItem(k) {
      map.delete(k);
    },
  };
}

function runVectors(vectorsFile) {
  const vectors = JSON.parse(fs.readFileSync(vectorsFile, "utf8"));
  const results = [];
  let passed = 0;
  for (const v of vectors) {
    const got = seo.classifyTrafficSource(
      v.referrer_url || "",
      v.utm_source || "",
      v.utm_medium || "",
      v.utm_campaign || "",
      v.user_agent || ""
    );
    const ok = got === v.expected;
    if (ok) passed += 1;
    results.push({
      id: v.id,
      expected: v.expected,
      got,
      ok,
    });
  }
  console.log(JSON.stringify({ total: vectors.length, passed, failed: vectors.length - passed, results }, null, 2));
  process.exit(passed === vectors.length ? 0 : 1);
}

function runRuntimeChecks() {
  const checks = {};

  // 1. Static zero-cookie & zero-localStorage check on analytics_seo_patch.js
  const srcText = fs.readFileSync(patchPath, "utf8");
  const stripped = srcText.replace(/\/\*[\s\S]*?\*\//g, "").replace(/\/\/.*$/gm, "");
  checks.no_cookie_api = !/document\.cookie/i.test(stripped);
  checks.no_localstorage_api = !/localStorage/i.test(stripped);
  checks.no_ip_lookup_urls = !/ipify|ipinfo|ip-api|geoip/i.test(stripped);

  // 2. Runtime sessionStorage isolation + PII scrubbing test
  const sess = makeMemoryStorage();
  const ctx1 = seo.captureSessionSeoContext({
    search: "?utm_source=Reddit&utm_medium=Social&utm_campaign=MW311A_Rei_Launch&utm_content=user@example.com",
    pathname: "/rei/",
    referrer: "https://out.reddit.com/t3_abc",
    userAgent: "Mozilla/5.0",
    sessionStorage: sess,
  });
  checks.utm_source_captured = ctx1.utm_source === "reddit";
  checks.utm_medium_captured = ctx1.utm_medium === "social";
  checks.utm_campaign_captured = ctx1.utm_campaign === "mw311a_rei_launch";
  checks.pii_email_scrubbed = ctx1.utm_content === "";
  checks.landing_path_captured = ctx1.landing_path === "/rei/";
  checks.search_engine_captured = ctx1.search_engine === "reddit";

  // 3. Multi-page persistence inside same tab session (landing_path preserved!)
  const ctx2 = seo.captureSessionSeoContext({
    search: "",
    pathname: "/",
    referrer: "https://cosplaydad3d.web.app/rei/",
    userAgent: "Mozilla/5.0",
    sessionStorage: sess,
  });
  checks.landing_path_persisted_on_nav = ctx2.landing_path === "/rei/";
  checks.source_persisted_on_nav = ctx2.search_engine === "reddit";
  checks.campaign_persisted_on_nav = ctx2.utm_campaign === "mw311a_rei_launch";

  // 4. v1-compat Firestore fields check (exact 10 keys, lengths within firestore.rules)
  const baseFields = {
    day: { stringValue: "2026-12-28" },
    ts: { stringValue: "2026-12-28T12:00:00.000Z" },
    event: { stringValue: "pageview" },
    path: { stringValue: "/rei" },
    target: { stringValue: "model=MW_311A" },
    source: { stringValue: "direct" },
    device: { stringValue: "mobile" },
    vid: { stringValue: "v_1234567890" },
    sid: { stringValue: "s_1234567890" },
    is_new: { booleanValue: true },
  };
  const v1 = seo.enrichFirestoreFields(baseFields, ctx1, { extendedSchema: false });
  const expectedV1Keys = ["day", "device", "event", "is_new", "path", "sid", "source", "target", "ts", "vid"];
  checks.v1_exact_10_keys = JSON.stringify(Object.keys(v1).sort()) === JSON.stringify(expectedV1Keys);
  checks.v1_target_under_180 = v1.target.stringValue.length <= 180;
  checks.v1_source_under_64 = v1.source.stringValue.length <= 64 && v1.source.stringValue === "reddit";
  checks.v1_encodes_utm_campaign = v1.target.stringValue.includes("utm_c=mw311a_rei_launch");

  // 5. v2-extended Firestore fields check
  const v2 = seo.enrichFirestoreFields(baseFields, ctx1, { extendedSchema: true });
  checks.v2_has_utm_source = v2.utm_source && v2.utm_source.stringValue === "reddit";
  checks.v2_has_landing_path = v2.landing_path && v2.landing_path.stringValue === "/rei/";
  checks.v2_has_search_engine = v2.search_engine && v2.search_engine.stringValue === "reddit";
  checks.v2_no_pii_content = !v2.utm_content;

  // 6. IPv4 and long-digit PII scrubbing check
  checks.ipv4_scrubbed = seo.sanitizeParam("192.168.1.45", 48) === "";
  checks.phone_digits_scrubbed = seo.sanitizeParam("5551234567", 48) === "";

  const allPassed = Object.values(checks).every(Boolean);
  console.log(JSON.stringify({ ok: allPassed, checks, v1_sample: v1, v2_sample: v2 }, null, 2));
  process.exit(allPassed ? 0 : 1);
}

function runMergedTest(mergedFile) {
  const code = fs.readFileSync(mergedFile, "utf8");
  const sentPayloads = [];
  let cookieTouched = false;

  function runScenario({ url, referrer, userAgent, localInit, clickHref, clickDataModel }) {
    sentPayloads.length = 0;
    const u = new URL(url);
    const localStore = makeMemoryStorage();
    const sessStore = makeMemoryStorage();
    for (const [k, v] of Object.entries(localInit || {})) localStore.setItem(k, v);

    const listeners = {};
    const doc = {
      referrer: referrer || "",
      readyState: "complete",
      getElementById: () => null,
      createElement: () => ({ style: {}, remove() {} }),
      body: { appendChild() {} },
      addEventListener(type, fn) {
        listeners[type] = fn;
      },
    };
    Object.defineProperty(doc, "cookie", {
      get() {
        cookieTouched = true;
        return "";
      },
      set() {
        cookieTouched = true;
      },
    });

    const win = {
      location: {
        href: u.href,
        origin: u.origin,
        protocol: u.protocol,
        hostname: u.hostname,
        pathname: u.pathname,
        search: u.search,
      },
      innerWidth: 1280,
      localStorage: localStore,
      sessionStorage: sessStore,
    };

    const sandbox = {
      window: win,
      document: doc,
      navigator: { userAgent: userAgent || "Mozilla/5.0 (Windows NT 10.0; Win64; x64)", webdriver: false },
      screen: { width: 1280 },
      URL,
      URLSearchParams,
      Set,
      Map,
      Date,
      Math,
      JSON,
      String,
      Object,
      Array,
      Uint8Array,
      decodeURIComponent,
      parseInt,
      setTimeout: () => 0,
      crypto: {
        getRandomValues(arr) {
          for (let i = 0; i < arr.length; i += 1) arr[i] = (i * 37 + 13) & 255;
          return arr;
        },
      },
      fetch(endpoint, opts) {
        sentPayloads.push({ endpoint, body: JSON.parse(opts.body) });
        return Promise.resolve({ ok: true });
      },
    };
    sandbox.globalThis = sandbox;
    win.window = win;

    vm.runInNewContext(code, sandbox, { filename: mergedFile });

    if (clickHref && listeners.click) {
      listeners.click({
        target: {
          closest() {
            return {
              getAttribute(attr) {
                if (attr === "href") return clickHref;
                if (attr === "data-model") return clickDataModel || "";
                return "";
              },
            };
          },
        },
      });
    }

    return {
      payloads: sentPayloads.slice(),
      localKeys: Array.from(localStore._map.keys()),
      sessKeys: Array.from(sessStore._map.keys()),
      cd3dTrackExists: typeof win.cd3dTrack === "function",
    };
  }

  const s1 = runScenario({
    url: "https://cosplaydad3d.web.app/rei/?utm_source=google&utm_medium=images&utm_campaign=rei_pins",
    referrer: "https://images.google.co.uk/imgres?imgurl=foo",
    clickHref: "/files/dl/mw311a_rei/MW_311A_Rei_SinglePrint_3Color_AMS_Bambu_P2S.3mf",
  });

  const s2 = runScenario({
    url: "https://cosplaydad3d.web.app/links.html",
    referrer: "https://www.yeggi.com/q/rei+headset/",
    clickHref: "https://makerworld.com/en/models/3895165",
    clickDataModel: "MW_61_World_Tree_Pauldron",
  });

  const s3Notrack = runScenario({
    url: "https://cosplaydad3d.web.app/rei/",
    referrer: "https://www.google.com/",
    localInit: { cd3d_notrack: "1" },
  });

  const s4Bot = runScenario({
    url: "https://cosplaydad3d.web.app/rei/",
    referrer: "https://www.google.com/",
    userAgent: "Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)",
  });

  const expectedV1Keys = ["day", "device", "event", "is_new", "path", "sid", "source", "target", "ts", "vid"];
  const firstFields = (s1.payloads[0] && s1.payloads[0].body && s1.payloads[0].body.fields) || {};
  const firstKeys = Object.keys(firstFields).sort();
  const isV1Payload = JSON.stringify(firstKeys) === JSON.stringify(expectedV1Keys);
  const isV2Payload = firstFields.utm_source && firstFields.landing_path && firstFields.search_engine;

  const checks = {
    cookie_never_touched: !cookieTouched,
    cd3dTrack_preserved: s1.cd3dTrackExists,
    s1_sent_2_events: s1.payloads.length === 2,
    s1_schema_valid: isV1Payload || Boolean(isV2Payload),
    s1_pageview_source_google_images:
      s1.payloads[0] && s1.payloads[0].body.fields.source.stringValue === "google_images",
    s1_download_event_tracked:
      s1.payloads[1] &&
      s1.payloads[1].body.fields.event.stringValue === "download" &&
      s1.payloads[1].body.fields.target.stringValue.endsWith(".3mf"),
    s1_no_utm_in_localstorage: !s1.localKeys.some((k) => k.includes("utm") || k.includes("lp")),
    s2_yeggi_source_tracked:
      s2.payloads[0] && s2.payloads[0].body.fields.source.stringValue === "yeggi_aggregator",
    s2_mw_click_tracked:
      s2.payloads[1] &&
      s2.payloads[1].body.fields.event.stringValue === "click_mw" &&
      s2.payloads[1].body.fields.target.stringValue === "MW_61_World_Tree_Pauldron",
    s3_notrack_blocks_all: s3Notrack.payloads.length === 0,
    s4_bot_blocked: s4Bot.payloads.length === 0,
  };

  const ok = Object.values(checks).every(Boolean);
  console.log(JSON.stringify({ ok, mode: isV2Payload ? "v2_extended" : "v1_compat", checks, s1_first: s1.payloads[0] || null }, null, 2));
  process.exit(ok ? 0 : 1);
}

const args = process.argv.slice(2);
if (args[0] === "--vectors" && args[1]) {
  runVectors(args[1]);
} else if (args[0] === "--runtime-checks") {
  runRuntimeChecks();
} else if (args[0] === "--merged-test" && args[1]) {
  runMergedTest(args[1]);
} else {
  console.error("Usage: node verify_analytics_js.js --vectors <json> | --runtime-checks | --merged-test <js>");
  process.exit(2);
}
