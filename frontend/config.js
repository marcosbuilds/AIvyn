window.AIVYN_CONFIG = Object.freeze({
  // app.itsaivyn.com prefers the canonical API host and keeps the current
  // ACLClouds origin as a real fallback until the DNS cutover is complete.
  apiOrigins: [
    "https://api.itsaivyn.com",
    "https://orbit-8781dee9.aclclouds.online",
  ],
  // Public Turnstile site key for browser login. Set this to the key paired
  // with AIVYN_TURNSTILE_SECRET_KEY on the backend; never place the secret here.
  turnstileSiteKey: "0x4AAAAAAGrfCcAsYcemamE8",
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
  if (!isCanonicalDomain) return path;
  const origin = window.AIVYN_CONFIG.surfaceOrigins[surface];
  return origin ? `${origin}${path.startsWith("/") ? path : `/${path}`}` : path;
};
