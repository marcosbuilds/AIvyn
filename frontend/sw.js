const CACHE = "aivyn-shell-v10";
const ASSETS = [
  "/",
  "/site.css",
  "/site.js",
  "/route.js",
  "/legal.css",
  "/privacy/",
  "/terms/",
  "/account/",
  "/account/account.css",
  "/account/account.js",
  "/app/",
  "/app/app.css",
  "/app/app.js",
  "/config.js",
  "/mascot.css",
  "/mascot.js",
  "/manifest.webmanifest",
  "/assets/aivyn-ai-icon-256.webp",
  "/assets/aivyn-ai-icon-720.webp",
  "/assets/aivyn-horizontal.png",
  "/assets/aivyn-horizontal-paper.png",
  "/assets/aivyn-mascot.png",
  "/assets/aivyn-mascot-96.webp",
  "/assets/mascot/aivyn-mascote.svg",
  "/assets/icons/ui/ai.svg",
  "/assets/icons/ui/apps.svg",
  "/assets/icons/ui/arrow-right.svg",
  "/assets/icons/ui/arrow-left.svg",
  "/assets/icons/ui/device.svg",
  "/assets/icons/ui/focus.svg",
  "/assets/icons/ui/memory.svg",
  "/assets/icons/ui/monitor-off.svg",
  "/assets/icons/ui/refresh.svg",
  "/assets/icons/ui/settings.svg",
];
self.addEventListener("install", (event) => event.waitUntil(caches.open(CACHE).then((cache) => cache.addAll(ASSETS))));
self.addEventListener("install", (event) => event.waitUntil(self.skipWaiting()));
self.addEventListener("activate", (event) => event.waitUntil(
  caches.keys().then((keys) => Promise.all(keys.filter((key) => key !== CACHE).map((key) => caches.delete(key))))
    .then(() => self.clients.claim()),
));
self.addEventListener("fetch", (event) => {
  if (event.request.method !== "GET") return;
  event.respondWith(fetch(event.request).catch(() => caches.match(event.request)));
});

