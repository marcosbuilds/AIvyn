document.querySelector("#year")?.replaceChildren(document.createTextNode(String(new Date().getFullYear())));

document.querySelectorAll("[data-surface]").forEach((link) => {
  const surface = link.dataset.surface;
  const path = link.getAttribute("href") || "/";
  if (typeof window.aivynSurfaceUrl === "function") link.href = window.aivynSurfaceUrl(surface, path);
});

// The API owns the AIvyn session on the API host. This same-site credentialed
// check keeps authenticated users in the app if they return to the public root.
if (["/", "/index.html"].includes(window.location.pathname)) {
  const apiOrigin = window.AIVYN_CONFIG.apiOrigins?.[0];
  let checking = false;
  const keepAuthenticatedUsersInApp = async () => {
    if (checking || !apiOrigin) return;
    checking = true;
    try {
      const response = await fetch(`${apiOrigin.replace(/\/$/, "")}/api/auth/me`, {
      credentials: "include",
      cache: "no-store",
      });
      if (response.ok) {
        const appUrl = typeof window.aivynSurfaceUrl === "function"
          ? window.aivynSurfaceUrl("app", "/app/#home")
          : "/app/#home";
        window.location.replace(appUrl);
      }
    } catch {
      // A network or CORS failure keeps the public page usable.
    } finally {
      checking = false;
    }
  };
  keepAuthenticatedUsersInApp();
  window.addEventListener("pageshow", (event) => {
    if (event.persisted) keepAuthenticatedUsersInApp();
  });
}
