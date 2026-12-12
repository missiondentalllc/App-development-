// Court Rotation — offline cache. Bump VERSION when any file changes.
const VERSION = "court-rotation-v16";
const FILES = ["./", "index.html", "config.js", "sync.js", "manifest.json", "icon-192.png", "icon-512.png"];
const FB = "https://www.gstatic.com/firebasejs/13.5.0/";
const FB_FILES = [FB + "firebase-app.js", FB + "firebase-firestore.js"];

self.addEventListener("install", (e) => {
  e.waitUntil(caches.open(VERSION).then(async (c) => {
    await c.addAll(FILES);
    // The sharing library: cache it too, but don't fail the install if it can't be fetched.
    await Promise.all(FB_FILES.map((u) => c.add(u).catch(() => {})));
  }).then(() => self.skipWaiting()));
});
self.addEventListener("activate", (e) => {
  e.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(keys.filter((k) => k !== VERSION).map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});
// Only the app's own files and the Firebase library are cached. Database traffic passes straight through.
self.addEventListener("fetch", (e) => {
  const url = e.request.url;
  if (e.request.method !== "GET") return;
  if (!url.startsWith(self.location.origin) && !url.startsWith(FB)) return;
  e.respondWith(
    caches.match(e.request, { ignoreSearch: true }).then((hit) => {
      const net = fetch(e.request).then((res) => {
        if (res && res.ok) { const copy = res.clone(); caches.open(VERSION).then((c) => c.put(e.request, copy)); }
        return res;
      }).catch(() => hit || caches.match("index.html"));
      return hit || net;
    })
  );
});
