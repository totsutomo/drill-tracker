// Service worker: Network-First app-shell cache so Drill opens and accepts ratings offline.
// API responses (/api/*) are cached separately in IndexedDB by app.js, so SW never caches /api/*.

const SHELL_CACHE = "drill-shell-v1";
const PRECACHE_URLS = [
  "/",
  "/manifest.json",
  "/config.js",
  "/static/icon-192.png",
  "/static/icon-512.png",
];

self.addEventListener("install", (event) => {
  event.waitUntil(
    caches
      .open(SHELL_CACHE)
      .then((cache) => Promise.allSettled(PRECACHE_URLS.map((u) => cache.add(u))))
      .catch(() => {})
  );
  self.skipWaiting();
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches
      .keys()
      .then((keys) => Promise.all(keys.filter((k) => k !== SHELL_CACHE).map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

function isShellRequest(url) {
  return (
    url.pathname === "/" ||
    url.pathname === "/manifest.json" ||
    url.pathname === "/config.js" ||
    url.pathname.startsWith("/static/")
  );
}

// Keep only the latest ?v=... copy for versioned static assets like /static/app.js?v=...
async function pruneOldVersionedCopies(cache, requestUrl) {
  if (!requestUrl.pathname.startsWith("/static/") || !requestUrl.search) return;
  const keys = await cache.keys();
  await Promise.all(
    keys.map((req) => {
      const u = new URL(req.url);
      if (u.pathname === requestUrl.pathname && u.href !== requestUrl.href) {
        return cache.delete(req);
      }
      return null;
    })
  );
}

self.addEventListener("fetch", (event) => {
  const req = event.request;
  if (req.method !== "GET") return;
  const url = new URL(req.url);
  if (url.origin !== self.location.origin) return;
  if (url.pathname.startsWith("/api/")) return;
  if (!isShellRequest(url)) return;

  event.respondWith(
    fetch(req)
      .then((res) => {
        if (res && res.ok) {
          const copy = res.clone();
          caches.open(SHELL_CACHE).then((cache) => {
            cache.put(req, copy).then(() => pruneOldVersionedCopies(cache, url));
          });
        }
        return res;
      })
      .catch(async () => {
        const cache = await caches.open(SHELL_CACHE);
        const exact = await cache.match(req);
        if (exact) return exact;
        if (req.mode === "navigate" || url.pathname === "/") {
          const root = await cache.match("/");
          if (root) return root;
        }
        // Fallback ignoring ?v=... query string if exact match wasn't cached
        const byPath = await cache.match(url.pathname, { ignoreSearch: true });
        if (byPath) return byPath;
        throw new Error("offline and not cached");
      })
  );
});
