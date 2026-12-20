# Tasks

## 1. API under /api with an app factory (server)

- [ ] 1.1 Add `httpx` to `[dev-packages]` in `crawler/Pipfile` and verify `pipenv run python -c "import httpx"` succeeds
- [ ] 1.2 Move every endpoint of `crawler/server.py` onto `APIRouter(prefix="/api")` and introduce `create_app(ui_dir)` that adds CORS and includes the router. Keep `app = create_app(...)` at module level, and verify `python -c "import server"` works from `crawler/`
- [ ] 1.3 Add `crawler/tests/test_server.py` with `TestClient(create_app(None))` cases: `GET /api/health` returns `{"status": "ok"}`, `GET /health` does not return the health payload, and a CORS preflight from `http://localhost:3000` on `/api/heaps` is allowed. Verify with `make test-unit`

## 2. Serve the UI bundle from the server

- [ ] 2.1 Implement `resolve_ui_dir()` (frozen `sys._MEIPASS/ui_dist`, then `crawler/ui_dist`, else `None`, logging API-only mode) and mount `StaticFiles(directory=ui_dir, html=True)` at `/` after the router in `create_app`. Verify with `python server.py`: `/api/health` answers when no `ui_dist` exists
- [ ] 2.2 Extend `test_server.py` using a temporary dir containing `index.html`, `heaps/index.html` and `_next/app.js`: `GET /` returns the index, `GET /heaps/` returns the heaps page, the JS file comes back with a JavaScript content type, `GET /api/health` still returns the API payload, and `GET /` with `create_app(None)` returns 404. Verify with `make test-unit`
- [ ] 2.3 Add `ui_dist/` to `crawler/.gitignore` and verify `git check-ignore crawler/ui_dist/index.html` matches

## 3. UI: same-origin API and static export

- [ ] 3.1 In `ui/kouign-amann-ui/app/lib/api.ts`, set `API_BASE_URL` from `process.env.NEXT_PUBLIC_API_BASE_URL ?? ''` and add an `apiUrl(path)` helper that prefixes `/api`. Route `getJson`, `pictureUrl` and `thumbnailUrl` through it, and verify `yarn lint` passes
- [ ] 3.2 Replace the local `API_BASE_URL` constant and the raw fetch URLs in `app/page.tsx` (`/picture-list`, `/picture`, `/directories`) with `apiUrl(...)`, and verify `grep -rn "localhost:8000" app` returns nothing
- [ ] 3.3 Move `app/heaps/[heapId]/page.tsx` to `app/heaps/view/page.tsx`, reading `id` via `useSearchParams()` inside a `<Suspense>` boundary and showing an error state when `id` is missing. Update the links in `app/heaps/page.tsx` to `/heaps/view/?id=<encoded id>`, and verify in `yarn dev` (with `NEXT_PUBLIC_API_BASE_URL=http://localhost:8000` and the server running) that clicking a heap opens its detail page
- [ ] 3.4 Set `output: 'export'` and `trailingSlash: true` in `next.config.ts`, and verify `yarn build` produces `out/index.html`, `out/heaps/index.html`, `out/heaps/view/index.html` and `out/404.html`
- [ ] 3.5 Document `NEXT_PUBLIC_API_BASE_URL` for dev in `ui/kouign-amann-ui/README.md` and verify the documented `yarn dev` command works as written

## 4. Build target and kouign-amann-ui command

- [ ] 4.1 Add the `build-ui` target to `crawler/Makefile` (unset `NEXT_PUBLIC_API_BASE_URL`, `yarn install --frozen-lockfile`, `yarn build`, replace `ui_dist/` with `out/`). Verify `make build-ui` creates `crawler/ui_dist/index.html`, and that `python server.py` then serves the UI at `http://localhost:8000/` with working heaps pages calling `/api/...`
- [ ] 4.2 Create `crawler/kouign-amann-ui.py` (click: `--host` defaulting to `127.0.0.1`, `--port` as `IntRange(1, 65535)` defaulting to `8000`, logs the URL, runs `uvicorn.run(app, ...)` without reload). Verify `python kouign-amann-ui.py --port 9000` logs `http://127.0.0.1:9000/` and serves the UI, and that `--port notanumber` exits non-zero with a usage error
- [ ] 4.3 Add a click `CliRunner` test that checks the invalid `--port` value exits non-zero without starting uvicorn (patch `uvicorn.run`), and that the defaults pass `127.0.0.1`/`8000`. Verify with `make test-unit`

## 5. Binaries and installers

- [ ] 5.1 Add the `publish-ui-linux` and `publish-ui-macos` targets (depending on `build-ui`, `test-unit` and `style-check`; `--add-data` for `ui_dist`, using an absolute path with `--specpath spec`; uvicorn hidden imports). Verify `make publish-ui-linux` produces `dist/kouign-amann-ui-linux-<semver>`
- [ ] 5.2 Smoke-test the frozen binary from a directory outside the repo: run it, then check that `curl http://127.0.0.1:8000/api/health` returns `{"status":"ok"}` and that `curl http://127.0.0.1:8000/` returns the UI HTML
- [ ] 5.3 Update `package-deb` and `package-macos` to also install `kouign-amann-ui`, and update the description in `packages/debian/control-template`. Verify with `dpkg-deb -c ../packages/debian/kouign-amann.deb` that the listing contains both `usr/local/bin/kouign-amann` and `usr/local/bin/kouign-amann-ui`
- [ ] 5.4 Document the new make targets, the `/api` prefix, the `kouign-amann-ui` command and its `--host`/`--port` flags, and the Node/yarn build requirement in `CLAUDE.md` (and the README if relevant). Verify the documented commands match the Makefile

## 6. Integration check

- [ ] 6.1 From a clean checkout: `make build-ui`, `make test-unit` and `make style-check` all pass, and with `python server.py` the home page, the heaps list, the heap detail page (with thumbnails and the lightbox) and the picture-list flow all work in the browser at `http://localhost:8000/`

## Workflow follow-up

- Work on a feature branch from an up-to-date `develop`, with one conventional commit per task group and the linter (`make style`) in the last commit before the PR.
- Open the PR against `develop`, flag the `/api` prefix as a breaking change, and reference the issue if one exists (`Fixes #<id>`).
- Archive the change after merge.
