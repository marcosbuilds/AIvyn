# Browser authentication

The app login uses a Turnstile token because the API validates one on every login request. `config.js` contains the public Turnstile site key. The backend must use its matching `AIVYN_TURNSTILE_SECRET_KEY`; the site key is public, and the secret belongs only in the backend environment.

When `turnstileSiteKey` is empty, the app login remains unavailable and explains that verification is unavailable. Keep this fail-closed behavior; a checkbox or client-only bypass is not a substitute for a verified token. Verify the configured key pair in staging before relying on the login flow.

The account creation page currently follows a separate API contract. The backend signup route does not require a Turnstile token in the current source.
