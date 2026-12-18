/* Service worker for the Mock CBT.
   Everything is cached on first visit so the app works offline.
   The block between the PRECACHE markers is rewritten by tools/build.py. */
/*PRECACHE:START*/
const VERSION = "3868d51434";
const PRECACHE = [
 "./",
 "index.html",
 "manifest.webmanifest",
 "icons/apple-touch-icon.png",
 "icons/icon-192.png",
 "icons/icon-512.png",
 "icons/icon-maskable-512.png",
 "subjects/bank-technology-landscape.html",
 "subjects/project-management.html",
 "subjects/sdlc-and-testing.html",
 "subjects/personal-effectiveness.html",
 "subjects/communication-skills.html",
 "subjects/emotional-intelligence.html",
 "subjects/tech-grc.html",
 "subjects/sql-fundamentals.html",
 "subjects/networking-fundamentals.html",
 "subjects/python-basics-and-problem-solving.html",
 "subjects/cloud-computing.html",
 "subjects/understanding-banking.html",
 "subjects/technology-in-modern-banking.html",
 "subjects/linux-operating-system.html",
 "subjects/windows-os-and-virtualization.html",
 "subjects/agile-scrum.html",
 "subjects/sql-day-2-query-practice.html",
 "subjects/cybersecurity-threats-attacks-i.html",
 "subjects/cybersecurity-threats-attacks-ii.html",
 "assets/uml/activity.svg",
 "assets/uml/class.png",
 "assets/uml/communication.svg",
 "assets/uml/component.png",
 "assets/uml/composite-structure.png",
 "assets/uml/deployment.svg",
 "assets/uml/interaction-overview.svg",
 "assets/uml/interaction.svg",
 "assets/uml/object.png",
 "assets/uml/package.svg",
 "assets/uml/profile.svg",
 "assets/uml/sequence.svg",
 "assets/uml/timing.svg",
 "assets/uml/use-case.svg"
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
  const url = new URL(req.url);
  if (req.mode === "navigate" || url.pathname.endsWith("/index.html") || url.pathname === "./") {
    e.respondWith(
      fetch(req).then(res => {
        if (res && res.ok) {
          return caches.open(CACHE).then(cache => {
            cache.put("index.html", res.clone());
            return res;
          });
        }
        return caches.match("index.html");
      }).catch(() => caches.match("index.html"))
    );
    return;
  }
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
