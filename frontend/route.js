(() => {
  const host = window.location.hostname.toLowerCase();
  const path = window.location.pathname.replace(/\/+$/, "") || "/";
  const surfacePath = {
    "account.itsaivyn.com": "/account/",
    "app.itsaivyn.com": "/app/",
    "help.itsaivyn.com": "/help/",
  }[host];
  if (surfacePath && (path === "/" || path === "/index.html")) {
    window.location.replace(surfacePath + window.location.search + window.location.hash);
    return;
  }
  document.documentElement.classList.add("m-enter");
})();
