# Aivyn workspace

## Ownership

- `backend/` is the deploy root for ACLClouds. Its entry point is `main.py`.
- `frontend/` is the deploy root for Netlify. It is static and must not contain server secrets.
- `app/` contains platform clients (`windows/`, `android/`, `ios/`), the local
  agent (`agent/`) and scripts. Do not ship local state in a deploy ZIP.
- `local/` contains ignored machine state: caches, models, runtimes, logs,
  databases, previews and archives. It is never a deploy source.
- `shared/` may only contain small, dependency-light contracts used by both backend and app.
- `docs/` is repository-wide documentation.

## Product rules

- The product name is `aivyn`.
- The brand phrase is `AI that helps you Visualize Your Mind.`
- The PC always makes the final approval decision for a new device.
- Frontend copy should stay human, short, and non-technical. Do not expose protocol names, backend URLs, provider names, local paths, or implementation details in the main visual flow.
- Connection states must be honest: loading, finding the PC, waiting for approval, connected, unavailable, and retrying.
- Never show “forget this device” before a device is actually connected.

## Verification

- Run backend tests from `backend/` with the project virtual environment.
- Inspect the frontend at desktop and compact widths after UI changes.
- Keep two accent colors plus the black canvas as the visual system.
- Keep deploy artifacts under `backend/deploys/<date>/` and `frontend/deploys/<date>/`.
- Keep each source directory named after one responsibility. Generated or
  machine-specific material belongs in `local/`, not beside application code.
