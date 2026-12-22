# Browser authentication

The app login sends a Turnstile token with each login request, and the API validates that token. `config.js` holds the public site key; the matching `AIVYN_TURNSTILE_SECRET_KEY` belongs only in the backend environment.

When `turnstileSiteKey` is empty, login remains unavailable and the app explains that verification is unavailable. The client does not replace server validation with a checkbox or a local bypass.

Account creation uses a separate API contract. In the current backend source, the signup route does not require a Turnstile token.
