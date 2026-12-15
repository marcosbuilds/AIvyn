const CACHE = "aivyn-shell-v50";
const ASSETS = [
  "/",
  "/site.css?v=20261214-3",
  "/aivyn-watercolor.css?v=20261215-3",
  "/homepage.css?v=20261215-6",
  "/controls.css?v=20261214-1",
  "/focus.css?v=20261213-3",
  "/focus.js?v=20261213-1",
  "/site.js?v=20261215-1",
  "/transitions.css?v=20261214-2",
  "/route.js",
  "/legal.css?v=20261213-2",
  "/privacy/",
  "/terms/",
  "/account/",
  "/account/account.css?v=20261214-1",
  "/account/recovery/",
  "/app/",
  "/app/app.css?v=20261215-4",
  "/app/app.js?v=20261215-2",
  "/app/auth-popup.html",
  "/app/auth-popup.js?v=20261215-1",
  "/signup/",
  "/signup/signup.css?v=20261215-2",
  "/signup/signup.js?v=20261215-1",
  "/config.js?v=20261214-2",
  "/help/",
  "/help/help.css?v=20261214-1",
  "/mascot.css",
  "/mascot.js?v=20261212-13",
  "/manifest.webmanifest",
  "/assets/brand/symbol/network-icon.png",
  "/assets/brand/symbol/network-icon-720.webp",
  "/assets/brand/wordmark/AIvyn-primary-dark.svg?v=20261214-1",
  "/assets/brand/wordmark/AIvyn-primary-light.svg?v=20261214-2",
  "/assets/brand/wordmark/AIvyn-primary-light.png",
  "/assets/brand/mascot/Vyn-sem-sorriso.webp",
  "/assets/watercolor/aivyn-desktop-paper.png",
  "/assets/watercolor/homepage-paper-reference.png",
  "/assets/watercolor/aivyn-mobile-paper.png",
  "/assets/watercolor/continuity-atlas.png",
  "/assets/watercolor/continuity-atlas-warm.png",
  "/assets/watercolor/next-step-watercolor.png",
  "/assets/icons/ui/ai.svg",
  "/assets/icons/ui/apps.svg",
  "/assets/icons/ui/arrow-right.svg",
  "/assets/icons/ui/arrow-left.svg",
  "/assets/icons/ui/device.svg",
  "/assets/icons/ui/focus.svg",
  "/assets/icons/ui/help.svg",
  "/assets/icons/ui/memory.svg",
  "/assets/icons/ui/monitor-off.svg",
  "/assets/icons/ui/refresh.svg",
  "/assets/icons/ui/settings.svg",
  "/assets/icons/ui/sign-in.svg",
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

