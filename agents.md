# its AIvyn workspace

## Project map

- `its AIvyn` is the company and workspace. `AIvyn` is its official product
  platform. The independent `brain/` project develops agent runtime and
  research; Loran is its first model intended for AIvyn's launch, subject to
  quality and integration gates.
- `frontend/`, `backend/`, and `app/windows/` are AIvyn product code. Current
  delivery priority is the website and Windows app.
- `brain/` is the Brain project working tree. Keep its runtime, experiments,
  research, and model work inside this boundary. Do not add product identity,
  persona, or package names from AIvyn or Vyn to Brain. Integration with AIvyn
  must use an explicit neutral contract.
- `shared/` is only for small dependency-light contracts actually consumed by
  both projects. Avoid using it to blur ownership.
- `docs/` documents the AIvyn product and workspace. Brain owns its project
  documentation under `brain/docs/`.
- `local/` contains ignored machine state and is never a deploy source.
- `tools/` contains repository maintenance and asset tools, grouped by
  responsibility.

## Repository boundaries

This workspace currently has one Git root at its top level; `brain/` is not a
nested Git repository in this checkout. Preserve that fact when committing:
the workspace checkpoint may include both projects, but publishing AIvyn and
Brain must use their respective public repositories and reviewed project-only
changes. Never push a mixed workspace commit to either project repository.

## Product and safety rules

- Product name: `AIvyn`. Company/workspace name: `its AIvyn`.
- Brand phrase: `AI that helps you Visualize Your Mind.`
- The PC makes the final approval decision for a new device.
- Frontend copy stays human, short, and non-technical. Keep protocol names,
  backend URLs, provider names, local paths, and implementation details out of
  the main visual flow.
- Connection states must be honest: loading, finding the PC, waiting for
  approval, connected, unavailable, and retrying.
- Never show “forget this device” before a device is connected.
- Android and iOS are not current implementation priorities; do not create
  placeholder work as if those clients were available.

## Verification

- Backend tests run from `backend/` with the project virtual environment.
- Brain tests run from `brain/` with the project virtual environment; Windows
  requires the IANA timezone dependency in `brain/requirements.txt`.
- Inspect frontend changes at desktop and compact widths.
- Keep two accent colors plus the black canvas as the visual system.
- Keep deploy artifacts under `backend/deploys/<date>/` and
  `frontend/deploys/<date>/`.
- Generated and machine-specific material belongs in `local/`, not beside
  application source.
