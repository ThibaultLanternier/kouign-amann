# Proposal

## Why

The Next.js UI only runs today as a separate `next dev` process that calls a hardcoded `http://localhost:8000`, and only the CLI is packaged. That makes the UI impossible to deploy. We want one installable `kouign-amann-ui` command that starts the Python API and serves a pre-built UI from the same origin, shipped alongside the existing `kouign-amann` CLI.

## What Changes

- **BREAKING**: every REST endpoint of `crawler/server.py` moves under the `/api` prefix (`/picture-list` -> `/api/picture-list`, `/heaps` -> `/api/heaps`, `/health` -> `/api/health`, and so on). This frees `/` for the UI. Any API client outside this repository must update its URLs.
- The FastAPI server serves the statically exported UI (html/js/css) at `/` when a UI build is available, and runs API-only otherwise.
- The UI calls the API on the same origin by default. The `NEXT_PUBLIC_API_BASE_URL` environment variable can override the base URL in dev mode (for example `http://localhost:8000` with `yarn dev`). The duplicate hardcoded base URL in `app/page.tsx` is removed.
- The UI becomes statically exportable (`output: 'export'`). The dynamic heap detail route `/heaps/[heapId]` is replaced by a static page that reads the heap id from a query param (`/heaps/view/?id=<heapId>`).
- New `kouign-amann-ui` entry point that starts the server with the bundled UI. It listens on `127.0.0.1:8000` by default, and `--host` / `--port` flags override that.
- New `crawler/Makefile` targets:
  - `build-ui` builds the UI and copies the export into `crawler/ui_dist/` (gitignored).
  - `publish-ui-linux` and `publish-ui-macos` build a PyInstaller binary of the server that bundles the UI.
- `package-deb` and `package-macos` install both `kouign-amann` and `kouign-amann-ui`.

## Capabilities

### New Capabilities
- `http-api`: the REST API exposed by the Python server, including its `/api` URL namespace.
- `web-ui-hosting`: how the Python server serves the packaged web UI, and how the UI finds the API (same origin by default, env override in dev).
- `ui-server-command`: the `kouign-amann-ui` command (startup, default bind address, `--host` / `--port` flags).
- `release-packaging`: the make targets that build the UI, produce the two binaries, and package both into the deb/macOS installers.

### Modified Capabilities
<!-- None: no specs exist yet in openspec/specs/. -->

## Impact

- **Python** (`crawler/`): `server.py` (routing under `/api`, static mount, entry point), a new `kouign-amann-ui` entry script, new unit tests that use FastAPI `TestClient`, `Makefile`, `.gitignore` (`ui_dist/`), and a new PyInstaller spec for the UI binary.
- **UI** (`ui/kouign-amann-ui/`): `next.config.ts` (static export, trailing slash), `app/lib/api.ts` and `app/page.tsx` (base URL and `/api` paths), heap detail route moved to `app/heaps/view/`, and links in `app/heaps/page.tsx`.
- **Packaging** (`packages/debian`, `packages/macos`): a second binary to install, and an updated package description.
- **Build tooling**: building the UI binary now needs Node.js and yarn on the build machine.
- **Out of scope**: a Windows UI binary, opening a browser automatically, authentication on the API.
