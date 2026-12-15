const isLocalAivynPreview = ["localhost", "127.0.0.1"].includes(window.location.hostname);

window.AIVYN_CONFIG = Object.freeze({
  // Authenticated browser calls use an HttpOnly cookie on the canonical API
  // host. The local preview points at its isolated API process.
  apiOrigins: isLocalAivynPreview
    ? ["http://127.0.0.1:4179"]
    : ["https://api.itsaivyn.com"],
  // Public Turnstile site key for browser login. Set this to the key paired
  // with AIVYN_TURNSTILE_SECRET_KEY on the backend; never place the secret here.
  turnstileSiteKey: isLocalAivynPreview ? "" : "0x4AAAAAAGrfCcAsYcemamE8",
  localDevelopment: isLocalAivynPreview,
  surfaceOrigins: {
    public: "https://itsaivyn.com",
    app: "https://app.itsaivyn.com",
    account: "https://account.itsaivyn.com",
    help: "https://help.itsaivyn.com",
  },
});

window.aivynSurfaceUrl = (surface, path = "/") => {
  const hostname = window.location.hostname.toLowerCase();
  const isCanonicalDomain = hostname === "itsaivyn.com" || hostname.endsWith(".itsaivyn.com");
  const origin = window.AIVYN_CONFIG.surfaceOrigins[surface];
  // Identity is owned by itsaivyn and stays on its service even in the local
  // AIvyn preview. Other preview surfaces remain same-origin for local work.
  if (!isCanonicalDomain && surface !== "account") return path;
  return origin ? `${origin}${path.startsWith("/") ? path : `/${path}`}` : path;
};
