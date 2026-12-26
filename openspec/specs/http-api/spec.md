# http-api Specification

## Purpose

Defines the URL namespace of the REST API exposed by the Python server, so API routes never collide with the web UI's pages served from the same origin.

## Requirements

### Requirement: API endpoints are namespaced under /api
The server SHALL expose every REST endpoint under the `/api` path prefix. This covers picture lists, pictures, thumbnails, heaps, heap info, heap pictures, directories and health. Each endpoint SHALL keep its method, parameters and response body.

#### Scenario: Health check under /api
- **WHEN** a client sends `GET /api/health`
- **THEN** the server responds `200` with body `{"status": "ok"}`

#### Scenario: Heaps listing under /api
- **WHEN** a client sends `GET /api/heaps`
- **THEN** the server responds with the heaps list, in the format `GET /heaps` returned before this change

### Requirement: Un-prefixed API paths are no longer served as API
The server SHALL NOT answer the former un-prefixed API paths (for example `GET /health` or `GET /heaps`) with API responses.

#### Scenario: Former health path
- **WHEN** a client sends `GET /health`
- **THEN** the response is not the API health payload

### Requirement: Dev UI origin allowed by CORS
The server SHALL keep allowing cross-origin requests from `http://localhost:3000`, so the UI dev server can call the API.

#### Scenario: Preflight from dev UI
- **WHEN** a browser at `http://localhost:3000` sends a CORS preflight to `/api/heaps`
- **THEN** the response allows that origin
