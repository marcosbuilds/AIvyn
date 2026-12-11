document.querySelector("#year")?.replaceChildren(document.createTextNode(String(new Date().getFullYear())));

document.querySelectorAll("[data-surface]").forEach((link) => {
  const surface = link.dataset.surface;
  const path = link.getAttribute("href") || "/";
  if (typeof window.aivynSurfaceUrl === "function") link.href = window.aivynSurfaceUrl(surface, path);
});
