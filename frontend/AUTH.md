# Browser authentication

The app login uses a Turnstile token because the API validates one on every login request. Set `turnstileSiteKey` in `config.js` to the public site key paired with the backend's `AIVYN_TURNSTILE_SECRET_KEY`. The site key is public; the secret belongs only in the backend environment.

When `turnstileSiteKey` is empty, the app login remains unavailable and explains that verification is unavailable. Keep this fail-closed behavior; a checkbox or client-only bypass is not a substitute for a verified token.

The account creation page currently follows a separate API contract. The backend signup route does not require a Turnstile token in the current source.
