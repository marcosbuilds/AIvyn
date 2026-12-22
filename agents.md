# Aivyn workspace

## Ownership

- `backend/` is the ACLClouds deploy root. Its entry point is `main.py`.
- `frontend/` is the static Netlify deploy root and must not contain server secrets.
- `app/` contains platform clients, the local agent, and scripts.
- `brain/` is maintained as a separate research project. Do not import it into a production path without an explicit integration contract.
- `local/` contains ignored machine state such as caches, models, runtimes, logs, databases, previews, archives, and local license records. It is never a deploy source.
- `shared/` contains only small, dependency-light contracts used by the backend and app.
- `docs/` contains repository-wide documentation.

Keep generated and machine-specific material in `local/`, not beside application source. Keep each source directory focused on one responsibility.

## Product rules

- The product name is `aivyn`.
- The brand phrase is `AI that helps you Visualize Your Mind.`
- The PC makes the final decision on a new device.
- Frontend copy stays short and human. Do not expose protocol names, backend URLs, provider names, local paths, or implementation details in the main visual flow.
- Connection states must be honest: loading, finding the PC, waiting for approval, connected, unavailable, and retrying.
- Never show “forget this device” before a device is connected.

## Verification

- Run backend tests from `backend/` with the project virtual environment.
- Run Brain tests from its own repository with the environment declared there.
- Inspect the frontend at desktop and compact widths after UI changes.
- Keep two accent colors plus the black canvas as the visual system.
- Keep deploy artifacts under `backend/deploys/<date>/` and `frontend/deploys/<date>/`.
