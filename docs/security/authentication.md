# Authentication ownership

Production sign-in belongs to the independent itsaivyn identity service. The
AIvyn frontend offers **Continuar com itsaivyn** and sends the browser through
the backend's `/api/auth/itsaivyn/start` route. That server builds the OIDC
request; the itsaivyn service displays its account chooser inside a separate
440 × 680 px popup and owns sign-in,
registration, recovery and remembered accounts. AIvyn does not collect
itsaivyn passwords or create identity accounts.

The popup returns to an AIvyn page on the same origin. It sends only the random
flow state and success/error result; the opener verifies the origin, popup
window and state before exchanging a short-lived HttpOnly ticket. The backend
requires the configured issuer and a verified email claim. Session restoration
keeps login options hidden until the server confirms that no session is active;
an unavailable response offers retry.

The backend contains the OAuth start, callback and one-time session exchange
behind its server-only configuration. Local issuer, callback, scopes and claims
are documented in `docs/oidc-contract.md` in the separate identity-service
checkout. Production client
registration, domain routing and deployment still need to be confirmed before
production is enabled. Do not invent authorization query parameters or place a
client secret in `config.js`.

## Local preview

On the web frontend, `localhost` and `127.0.0.1` keep a separate test-only
login against the backend sandbox and the independent itsaivyn service at port
4180. The web UI shows native AIvyn login only in local development; the
preferred local route exercises the same OIDC client and account chooser as
production. The dev server requires
`AIVYN_ENV=development` and
`AIVYN_ALLOW_INSECURE_TURNSTILE=true` for its local Turnstile bypass. Never use
these settings in staging or production. The browser receives an `HttpOnly`
session cookie from the backend and keeps no account bearer in `localStorage` or
`sessionStorage`; its password stays in the ignored local credentials file and
its database stays under `local/data/local-test/`.

The Windows WPF client has a separate unresolved discrepancy: it still shows
email/password sign-in in `Release`, guarded by Turnstile. This does not match
decision 0014, which makes itsaivyn the product's identity entry point. Keep
the Windows path marked as unresolved until the product decision and code
agree.

The backend still exposes direct `/api/auth/login` and `/api/auth/signup`
routes for native AIvyn accounts. Direct login bypasses Turnstile only in an
explicitly allowed local development environment; elsewhere the backend
requires and verifies a Turnstile token. Signup remains blocked outside
development until email verification is ready. The account session belongs to
AIvyn; choosing an itsaivyn identity does not merge or share passwords.
