# ui-server-command Specification

## Purpose

Defines the `kouign-amann-ui` command, the installed entry point that starts the API server with the bundled web UI, and its network options.

## Requirements

### Requirement: Command starts server with bundled UI
Running `kouign-amann-ui` SHALL start the HTTP server and serve both the API under `/api` and the UI bundled in the command at `/`. It SHALL NOT require any file outside the command itself, apart from the user's existing kouign-amann configuration.

#### Scenario: Start installed command
- **WHEN** the user runs `kouign-amann-ui` on a machine where it was installed from the package
- **THEN** `http://127.0.0.1:8000/` serves the UI and `http://127.0.0.1:8000/api/health` returns `{"status": "ok"}`

### Requirement: Local-only bind by default
Without options, the command SHALL listen on `127.0.0.1`, port `8000`.

#### Scenario: Default bind
- **WHEN** the user runs `kouign-amann-ui` with no options
- **THEN** the server accepts connections on `127.0.0.1:8000` and not on other network interfaces

### Requirement: Host and port options
The command SHALL accept `--host <address>` and `--port <number>` options that set the listen address and port.

#### Scenario: Expose on LAN with custom port
- **WHEN** the user runs `kouign-amann-ui --host 0.0.0.0 --port 9000`
- **THEN** the server listens on all interfaces on port `9000`

#### Scenario: Invalid port
- **WHEN** the user runs `kouign-amann-ui --port notanumber`
- **THEN** the command exits with a non-zero status and a usage error, without starting the server

### Requirement: Startup message shows the URL
On startup, the command SHALL log the URL where the UI is reachable.

#### Scenario: Startup log
- **WHEN** the user runs `kouign-amann-ui --port 9000`
- **THEN** the console shows a line containing `http://127.0.0.1:9000/`
