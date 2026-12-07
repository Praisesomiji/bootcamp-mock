/* Service worker for the Mock CBT.
   Everything is cached on first visit so the app works offline.
   The block between the PRECACHE markers is rewritten by tools/build.py. */
/*PRECACHE:START*/
const VERSION = "51e2b8486a";
const PRECACHE = [
 "./",
 "index.html",
 "manifest.webmanifest",
 "icons/apple-touch-icon.png",
 "icons/icon-192.png",
 "icons/icon-512.png",
 "icons/icon-maskable-512.png",
 "subjects/tech-grc.html",
 "subjects/bank-technology-landscape.html",
 "subjects/project-management.html",
 "subjects/sdlc-and-testing.html",
 "subjects/communication-skills.html",
 "subjects/emotional-intelligence.html",
 "subjects/lab-software-and-tools.html",
 "subjects/data-protection-ndpr-ndpa.html",
 "subjects/personal-effectiveness.html",
 "subjects/risk-analysis-lab.html"
];
/*PRECACHE:END*/

const CACHE = "cbt-" + VERSION;

self.addEventListener("install", e => {
  e.waitUntil(caches.open(CACHE).then(c => c.addAll(PRECACHE)).then(() => self.skipWaiting()));
});

self.addEventListener("activate", e => {
  e.waitUntil(
    caches.keys()
      .then(keys => Promise.all(keys.filter(k => k.startsWith("cbt-") && k !== CACHE).map(k => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

// Stale-while-revalidate: answer from cache instantly, refresh the cache in the background,
// so edits you publish show up the next time the app is opened.
self.addEventListener("fetch", e => {
  const req = e.request;
  if (req.method !== "GET" || new URL(req.url).origin !== location.origin) return;
  e.respondWith(
    caches.open(CACHE).then(async cache => {
      const hit = await cache.match(req, { ignoreSearch: true });
      const net = fetch(req).then(res => {
        if (res && res.ok) cache.put(req, res.clone());
        return res;
      }).catch(() => null);
      if (hit) { e.waitUntil(net); return hit; }
      return (await net) || (req.mode === "navigate" ? cache.match("index.html") : Response.error());
    })
  );
});
