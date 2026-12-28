const CACHE_NAME = "cosplaydad3d-models-v19";
const SHELL_ASSETS = [
  "/",
  "/styles.css",
  "/model.css",
  "/model.js",
  "/model.html",
  "/models_catalog.json",
  "/analytics.js",
  "/app.js",
  "/catalog.json",
  "/manifest.webmanifest",
  "/forge.html",
  "/forge.css",
  "/rei/",
  "/asuka/",
  "/rina/",
  "/caitlyn/",
];

self.addEventListener("install", (event) => {
  self.skipWaiting();
  event.waitUntil(
    caches.open(CACHE_NAME).then((cache) => cache.addAll(SHELL_ASSETS).catch(() => {}))
  );
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches.keys().then((keys) =>
      Promise.all(keys.filter((k) => k !== CACHE_NAME).map((k) => caches.delete(k)))
    )
  );
  self.clients.claim();
});

self.addEventListener("fetch", (event) => {
  if (
    event.request.method !== "GET" ||
    event.request.url.includes("firestore.googleapis.com") ||
    event.request.url.includes("identitytoolkit.googleapis.com") ||
    event.request.url.includes("securetoken.googleapis.com") ||
    event.request.url.includes("/api/") ||
    event.request.url.includes("/files/dl/") ||
    event.request.url.endsWith(".3mf") ||
    event.request.url.endsWith(".zip") ||
    event.request.url.endsWith(".mp4") ||
    event.request.url.includes("localhost") ||
    event.request.url.includes("127.0.0.1") ||
    event.request.url.includes("trycloudflare.com")
  ) {
    return;
  }
  event.respondWith(
    fetch(event.request)
      .then((res) => {
        const clone = res.clone();
        caches.open(CACHE_NAME).then((c) => c.put(event.request, clone));
        return res;
      })
      .catch(() => caches.match(event.request))
  );
});
