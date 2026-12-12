// Court Rotation — offline cache. Bump VERSION when any file changes.
const VERSION = "court-rotation-v20";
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
  // The page itself: get the newest copy when online (gives up after 4 s), else use the saved copy.
  if (e.request.mode === "navigate" || /\/(index\.html)?$/.test(new URL(url).pathname)) {
    e.respondWith((async () => {
      const c = await caches.open(VERSION);
      try {
        const res = await Promise.race([
          fetch(url, { cache: "no-store" }),
          new Promise((_, rej) => setTimeout(() => rej(new Error("slow")), 4000)),
        ]);
        if (res && res.ok) { c.put(e.request, res.clone()); c.put("index.html", res.clone()); }
        return res;
      } catch (err) {
        return (await caches.match(e.request, { ignoreSearch: true })) || (await caches.match("index.html")) || Response.error();
      }
    })());
    return;
  }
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
