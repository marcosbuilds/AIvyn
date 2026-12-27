# AIvyn

AIvyn is the product platform and this repository owns its website, API,
Windows client, product documentation and maintenance tools.

## Project map

- `frontend/`: static web product.
- `backend/`: API and gateway.
- `app/`: Windows client, local agent and development scripts.
- `docs/`: product decisions, architecture, security, experience and operations.
- `tools/`: shared workspace utilities when they are genuinely product tools.

Brain is an independent project with a separate repository and release process.
See [the integration boundary](docs/architecture/brain-integration.md).

## Local state

Keep environments, databases, model files, logs and generated output under
ignored `local/`. In the aggregate workspace, local state is at the workspace
root; in a standalone AIvyn clone, it is at this repository root.
