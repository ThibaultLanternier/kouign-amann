# web-ui-hosting Specification

## Purpose

Covers how the Python server delivers the pre-built web UI to browsers, and how that UI finds the API, so the application can run as one same-origin process.

## Requirements

### Requirement: Server serves the packaged UI at the root
When a UI build is available, the server SHALL serve its static files (HTML, JavaScript, CSS, assets) from `/`. `/` SHALL return the UI home page.

#### Scenario: Home page
- **WHEN** a UI build is available and a browser requests `GET /`
- **THEN** the server responds `200` with the UI's `index.html`

#### Scenario: Static asset
- **WHEN** a UI build is available and a browser requests a JavaScript file referenced by the UI
- **THEN** the server responds `200` with that file and a JavaScript content type

#### Scenario: Page route
- **WHEN** a UI build is available and a browser requests `GET /heaps/`
- **THEN** the server responds `200` with the heaps page HTML

### Requirement: API takes precedence over UI files
The `/api` routes SHALL be handled by the API even when a UI build is available.

#### Scenario: API with UI present
- **WHEN** a UI build is available and a client requests `GET /api/health`
- **THEN** the server responds with the API health payload

### Requirement: Server runs API-only without a UI build
When no UI build is available, the server SHALL start and serve the API normally. It SHALL NOT fail at startup.

#### Scenario: No UI build
- **WHEN** the server starts without a UI build and a client requests `GET /api/health`
- **THEN** the server responds `200` with `{"status": "ok"}`

#### Scenario: Root without UI build
- **WHEN** the server runs without a UI build and a client requests `GET /`
- **THEN** the server responds `404`

### Requirement: UI calls the API on the same origin by default
The built UI SHALL send its API requests, image URLs included, to `/api/...` on the origin that served the page, unless a base URL override is configured.

#### Scenario: Packaged UI
- **WHEN** the UI is served by the Python server at `http://127.0.0.1:8000/` and loads the heaps page
- **THEN** it requests `http://127.0.0.1:8000/api/heaps`

### Requirement: API base URL override for development
The UI SHALL use the `NEXT_PUBLIC_API_BASE_URL` environment variable, when set, as the base URL for every API request.

#### Scenario: Dev server pointing to local API
- **WHEN** the UI runs with `yarn dev` and `NEXT_PUBLIC_API_BASE_URL=http://localhost:8000`
- **THEN** it requests `http://localhost:8000/api/heaps` to list heaps

### Requirement: Heap detail page addressed by query parameter
The heap detail page SHALL be reachable at `/heaps/view/?id=<heapId>`. The heaps list SHALL link each heap to that URL.

#### Scenario: Open a heap
- **WHEN** the user clicks a heap on the heaps page
- **THEN** the browser navigates to `/heaps/view/?id=<heapId>` and the page shows that heap's info and pictures

#### Scenario: Missing heap id
- **WHEN** the user opens `/heaps/view/` without an `id` parameter
- **THEN** the page shows an error state instead of calling the API with an empty id
