# Design

## Context

- `crawler/server.py` is one FastAPI module: a `lifespan` that builds the use cases from `ConfigFileManager`, about ten routes on the root path, CORS for `http://localhost:3000`, and a `__main__` that runs `uvicorn.run("server:app", host="0.0.0.0", port=8000, reload=True)`. There are no tests for it.
- Only `kouign-amann.py` (a click CLI) is packaged with PyInstaller (`publish-linux` / `publish-macos`). `package-deb` and `package-macos` copy that single binary.
- The UI (`ui/kouign-amann-ui`, Next 16, yarn) has only `'use client'` pages. It uses a hardcoded `API_BASE_URL = 'http://localhost:8000'` in `app/lib/api.ts`, plus a duplicate in `app/page.tsx`. The only dynamic route is `app/heaps/[heapId]/page.tsx`, which reads the id with `useParams`.
- The UI page `/heaps` and the API route `GET /heaps` share a path. This is why the API moves to `/api` (see proposal.md).

## Goals / Non-Goals

**Goals:**
- The same server code runs three ways: from source with reload (dev), from source with a local `ui_dist/`, and frozen in a PyInstaller binary with the UI embedded.
- Server routing and UI hosting can be unit-tested without the user's config or a real UI build.

**Non-Goals:**
- Server-side rendering, or any Node runtime in production.
- Caching headers or compression tuning for static files.
- Restructuring `server.py` beyond what routing and the app factory need.

## Decisions

### D1. Static export of the Next app
`next.config.ts` gets `output: 'export'` and `trailingSlash: true`. `yarn build` then writes `out/`, with pages as `index.html` files (`out/heaps/index.html`, `out/heaps/view/index.html`) and a `404.html`.
- `trailingSlash: true` lets Starlette's `StaticFiles(html=True)` resolve `/heaps/` to `heaps/index.html` and serve `404.html` without custom code. Without it, Next writes `heaps.html`, which `StaticFiles` does not map from `/heaps`.
- `images.unoptimized` is not needed: the UI only uses plain `<img>` tags pointing at API URLs (checked: no `next/image` import).
- *Alternative*: run `next start` behind a proxy. Rejected, because it needs Node at runtime and two processes.

### D2. Heap detail page via query param
`app/heaps/[heapId]/` becomes `app/heaps/view/page.tsx`, which reads `id` with `useSearchParams()`. The search-params part sits inside a `<Suspense>` boundary, which Next requires for static export. Links in `app/heaps/page.tsx` point to `` `/heaps/view/?id=${encodeURIComponent(heap.heap_id)}` ``.
- *Alternative*: keep `[heapId]` with a dummy `generateStaticParams` and a FastAPI fallback that rewrites `/heaps/*` to the placeholder HTML. Rejected: it's fragile with the client router and RSC payload paths.

### D3. API base URL resolution in the UI
`app/lib/api.ts` exports `API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL ?? ''` and an `apiUrl(path)` helper that returns `` `${API_BASE_URL}/api${path}` ``. Every fetch and image URL goes through it, `app/page.tsx` included, which drops its own constant.
- With an empty base, requests are relative (same origin). In dev, `.env.development.local` (already gitignored by `.env*`) or the shell sets the variable. The UI README documents `NEXT_PUBLIC_API_BASE_URL=http://localhost:8000`.
- `NEXT_PUBLIC_*` values are inlined at build time. `make build-ui` makes sure the variable is unset, so a dev value can't leak into the packaged bundle.
- *Alternative*: a Next `rewrites` proxy in dev. Rejected, because rewrites are unsupported with `output: 'export'` and they hide the override the user asked for.

### D4. App factory and `/api` router in the server
`server.py` is restructured as:
- `router = APIRouter(prefix="/api")`, holding every existing endpoint with its decorator switched from `@app.x` to `@router.x`, and its body unchanged.
- `create_app(ui_dir: Path | None) -> FastAPI` adds CORS, includes `router`, then, if `ui_dir` is an existing directory, mounts `StaticFiles(directory=ui_dir, html=True)` at `/` **last**, so `/api` takes precedence.
- The module-level `app = create_app(resolve_ui_dir())` stays, so `uvicorn server:app --reload` and `python server.py` keep working for dev.
- Tests call `create_app(tmp_ui_dir)` or `create_app(None)` with `TestClient(app)`, used without a context manager so `lifespan` (which reads user config) does not run for the routing and static tests. `/api/health` does not depend on the lifespan state.
- `httpx` is added to the dev packages (needed by `TestClient`).

### D5. Locating the UI bundle
`resolve_ui_dir()` returns the first existing directory among:
1. `Path(sys._MEIPASS) / "ui_dist"` when `getattr(sys, "frozen", False)` (PyInstaller one-file extraction dir),
2. `Path(__file__).parent / "ui_dist"` (source checkout after `make build-ui`),

and `None` otherwise. In that case the server logs that it is running API-only.

### D6. `kouign-amann-ui` entry point
A new `crawler/kouign-amann-ui.py` click command takes `--host` (default `127.0.0.1`) and `--port` (`click.IntRange(1, 65535)`, default `8000`). It logs `Kouign-Amann UI available at http://<host>:<port>/` and calls `uvicorn.run(app, host=host, port=port)`, passing the app **object**, without reload.
- Passing the object (not `"server:app"`) is required when frozen: PyInstaller does not ship `server.py` as an importable file, and reload spawns a subprocess that re-imports by name.
- click is used for consistency with the existing CLI. A click `IntRange` already gives the usage error and non-zero exit for an invalid port.

### D7. Build and packaging targets (`crawler/Makefile`)
- `build-ui`: `cd ../ui/kouign-amann-ui && env -u NEXT_PUBLIC_API_BASE_URL yarn install --immutable && env -u NEXT_PUBLIC_API_BASE_URL yarn build` (Yarn 4, pinned through `packageManager` in `package.json`), then `rm -rf ui_dist && cp -r ../ui/kouign-amann-ui/out ui_dist`.
- `publish-ui-linux: build-ui test-unit style-check` runs `pyinstaller --name kouign-amann-ui-linux-$(SEMVER_APP) -F --clean --add-data "ui_dist:ui_dist" <uvicorn hidden imports> ./kouign-amann-ui.py`. `publish-ui-macos` is the same with `--specpath spec --console` and the macOS name, mirroring the existing targets. Because `--specpath spec` makes relative paths resolve from `spec/`, the macOS `--add-data` uses an absolute `$(CURDIR)/ui_dist`.
- Hidden imports, needed because uvicorn loads its implementations by string: `uvicorn.logging`, `uvicorn.loops.auto`, `uvicorn.protocols.http.auto`, `uvicorn.protocols.websockets.auto`, `uvicorn.lifespan.on`. Some of these are covered by PyInstaller's uvicorn hook in recent versions. They are listed explicitly anyway, which is harmless.
- `package-deb` / `package-macos` copy `dist/kouign-amann-ui-<platform>-$(SEMVER_APP)` to `kouign-amann-ui` next to `kouign-amann`. The Debian control description becomes "Command line tool and web UI to backup photos".
- `crawler/.gitignore` (or the root one) gains `ui_dist/`.

## Risks / Trade-offs

- [Breaking `/api` prefix for external API clients] → Called out as **BREAKING** in the proposal and the PR description. The only known client is this UI, which is updated in the same change.
- [Frozen binary fails at runtime on a missing module (uvicorn's dynamic imports)] → Explicit hidden imports, plus a smoke-test task: run the binary and `curl /api/health` and `/`.
- [A dev `NEXT_PUBLIC_API_BASE_URL` inlined into the release bundle] → `build-ui` unsets it explicitly.
- [Binding to `0.0.0.0` exposes unauthenticated endpoints that list directories and serve pictures] → The default is `127.0.0.1`. LAN exposure needs an explicit `--host`.
- [`publish-ui-*` now needs Node.js and yarn on the build machine] → Documented in `CLAUDE.md` / README. `build-ui` fails fast with a non-zero exit if yarn is missing.
- [`StaticFiles` mounted at `/` returns its 404 for unknown paths, including unknown `/api/*` subpaths no route matches] → Acceptable: the status is still 404. API routes are registered first and always win.

## Migration Plan

1. Merge with the API and UI changes together, so the dev UI and the server stay compatible.
2. Developers set `NEXT_PUBLIC_API_BASE_URL=http://localhost:8000` for `yarn dev`.
3. Release: `make publish-linux publish-ui-linux package-deb` (macOS equivalent). Rollback is reinstalling the previous package. No data migration is involved.
