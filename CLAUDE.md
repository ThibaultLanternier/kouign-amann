# Application structure

## Python App

python code lives inside /crawler directory

three entry points for the application : 
- a CLI at /crawler/kouign-amann.py (packaged as `kouign-amann`)
- a REST server at /crawler/server.py, all endpoints are under the `/api` prefix. When a UI build is present in /crawler/ui_dist (or bundled in the binary) it is served from `/`
- /crawler/kouign-amann-ui.py (packaged as `kouign-amann-ui`) : starts the server with the UI, listens on 127.0.0.1:8000 by default, `--host` / `--port` to override

Code can be run using `pipenv` virtual env

Makefile contains multiple commands :
- `make init` : sets up the virtual env for Python
- `make test-unit` : runs the UNIT TEST 
- `make style` : will run the linter and fix the style
- `make style-check` : run linter and mypy in check mode
- `make build-ui` : builds the UI as a static export and copies it to /crawler/ui_dist (gitignored), needs Node.js and yarn
- `make publish-linux` : builds the CLI binary
- `make publish-ui-linux` : builds the `kouign-amann-ui` binary embedding the UI (runs `build-ui`)
- `make publish-macos` : builds one PyInstaller onedir bundle (spec: /crawler/kouign-amann-macos.spec) holding both commands and the UI (runs `build-ui`), unsigned
- `make package-deb` / `make package-macos` : builds the installer containing both commands. `package-macos` runs /packages/macos/build-pkg.sh and optionally signs and notarizes with `SIGN_APP_ID`, `SIGN_PKG_ID` and `NOTARY_PROFILE` (see /crawler/README.md)

## User Interface

User interface lives in /ui/kouign-amann-ui

It is a NextJS application

It uses the Python Server API as backend

The UI calls the API on the same origin by default. In dev, set `NEXT_PUBLIC_API_BASE_URL=http://localhost:8000` when running `yarn dev` to target the local Python server

The UI is statically exported (`output: 'export'`): no dynamic route segments, pass ids as query parameters (e.g. `/heaps/view/?id=<heapId>`)

The UI uses Yarn 4 (pinned with `packageManager` in package.json)
