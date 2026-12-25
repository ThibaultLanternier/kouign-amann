# release-packaging Specification

## Purpose

Defines the build commands that produce the web UI bundle and the release binaries, and how both commands are delivered in the platform installers.

## Requirements

### Requirement: Make target builds the UI bundle
`make build-ui`, run from `crawler/`, SHALL install the UI dependencies from the lockfile, build the static UI, and put the result in `crawler/ui_dist/`. Content from a previous build SHALL be replaced.

#### Scenario: Build UI
- **WHEN** a developer runs `make build-ui` in `crawler/`
- **THEN** `crawler/ui_dist/index.html` exists, and running the server from source serves it at `/`

#### Scenario: Build failure
- **WHEN** the UI build fails
- **THEN** `make build-ui` exits with a non-zero status

### Requirement: UI build output is not versioned
`crawler/ui_dist/` SHALL be ignored by git.

#### Scenario: Git status after build
- **WHEN** a developer runs `make build-ui` and then `git status`
- **THEN** no file under `crawler/ui_dist/` is reported

### Requirement: Make targets produce the UI binary
`make publish-ui-linux` and `make publish-ui-macos` SHALL build the UI bundle and produce a standalone `kouign-amann-ui` executable that embeds it. The executable SHALL be named with the same version scheme as the CLI binary (`kouign-amann-ui-<platform>-<semver>`).

#### Scenario: Linux UI binary
- **WHEN** a developer runs `make publish-ui-linux` on Linux
- **THEN** `crawler/dist/kouign-amann-ui-linux-<semver>` exists and starts the server with the UI when run

### Requirement: Installers ship both commands
`make package-deb` and `make package-macos` SHALL install the CLI as `kouign-amann` and the UI server as `kouign-amann-ui` in the same bin directory.

#### Scenario: Debian package contents
- **WHEN** the Debian package built by `make package-deb` is installed
- **THEN** both `/usr/local/bin/kouign-amann` and `/usr/local/bin/kouign-amann-ui` exist and are executable

#### Scenario: macOS package contents
- **WHEN** the macOS package built by `make package-macos` is installed
- **THEN** both `kouign-amann` and `kouign-amann-ui` are present in `/opt/homebrew/bin`
