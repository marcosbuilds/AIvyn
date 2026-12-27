import { marked } from "./vendor/marked.esm.js";
import DOMPurify from "./vendor/purify.es.mjs";

const markdownOptions = {
  gfm: true,
  breaks: true,
  async: false
};
const LINK_PROTOCOLS = new Set(["http:", "https:"]);
const IMAGE_PROTOCOLS = new Set(["http:", "https:", "data:"]);

export function renderMarkdown(target, value) {
  const source = typeof value === "string" ? value : String(value ?? "");
  const rendered = marked.parse(source, markdownOptions);
  target.innerHTML = DOMPurify.sanitize(rendered, {
    USE_PROFILES: { html: true },
    FORBID_TAGS: ["style", "iframe", "form", "button", "video", "audio", "object", "embed", "link", "meta"],
    FORBID_ATTR: ["style"]
  });

  target.querySelectorAll("a[href]").forEach((anchor) => {
    try {
      const url = new URL(anchor.getAttribute("href"), window.location.href);
      if (!LINK_PROTOCOLS.has(url.protocol)) {
        anchor.replaceWith(document.createTextNode(anchor.textContent || url.href));
        return;
      }
      anchor.href = url.href;
      anchor.target = "_blank";
      anchor.rel = "noopener noreferrer";
    } catch {
      anchor.replaceWith(document.createTextNode(anchor.textContent || "Link"));
    }
  });

  target.querySelectorAll("img").forEach((image) => {
    try {
      const url = new URL(image.getAttribute("src"), window.location.href);
      if (!IMAGE_PROTOCOLS.has(url.protocol)) {
        image.replaceWith(document.createTextNode(image.alt || "Imagem"));
        return;
      }
      image.referrerPolicy = "no-referrer";
      image.loading = "lazy";
      image.decoding = "async";
    } catch {
      image.replaceWith(document.createTextNode(image.alt || "Imagem"));
    }
  });

  target.querySelectorAll('input[type="checkbox"]').forEach((checkbox) => {
    checkbox.disabled = true;
    checkbox.tabIndex = -1;
    checkbox.setAttribute("aria-label", checkbox.checked ? "Concluído" : "Pendente");
  });
}

export function installMarkdownNavigation(container) {
  if (container.dataset.markdownNavigationBound === "true") return;
  container.dataset.markdownNavigationBound = "true";
  container.addEventListener("click", (event) => {
    const anchor = event.target instanceof Element
      ? event.target.closest(".message-content a[href]")
      : null;
    if (!anchor || event.defaultPrevented || event.button !== 0 || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
    const webview = window.chrome?.webview;
    if (!webview) return;
    event.preventDefault();
    webview.postMessage({ type: "browser.navigate", address: anchor.href });
  });
}
