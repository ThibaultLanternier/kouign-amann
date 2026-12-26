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
`make publish-ui-linux` SHALL build the UI bundle and produce a standalone `kouign-amann-ui` executable that embeds it. The executable SHALL be named with the same version scheme as the CLI binary (`kouign-amann-ui-<platform>-<semver>`). On macOS the UI server is produced by `make publish-macos` as part of the macOS bundle.

#### Scenario: Linux UI binary
- **WHEN** a developer runs `make publish-ui-linux` on Linux
- **THEN** `crawler/dist/kouign-amann-ui-linux-<semver>` exists and starts the server with the UI when run

### Requirement: Installers ship both commands
`make package-deb` and `make package-macos` SHALL make the CLI available as `kouign-amann` and the UI server as `kouign-amann-ui` in the same bin directory. The macOS package SHALL install the bundle in `/usr/local/lib/kouign-amann/` and link both commands into `/usr/local/bin`.

#### Scenario: Debian package contents
- **WHEN** the Debian package built by `make package-deb` is installed
- **THEN** both `/usr/local/bin/kouign-amann` and `/usr/local/bin/kouign-amann-ui` exist and are executable

#### Scenario: macOS package contents
- **WHEN** the macOS package built by `make package-macos` is installed
- **THEN** `/usr/local/lib/kouign-amann/` contains both executables, and `/usr/local/bin/kouign-amann` and `/usr/local/bin/kouign-amann-ui` are symlinks to them

#### Scenario: macOS commands run from the bin directory
- **WHEN** a user runs `kouign-amann --help` or `kouign-amann-ui` from a shell after installing the macOS package
- **THEN** the command starts normally, and `kouign-amann-ui` serves the UI at `/`

#### Scenario: macOS install without Homebrew
- **WHEN** the macOS package is installed on a Mac without Homebrew
- **THEN** the installation succeeds and both commands are available in `/usr/local/bin`

### Requirement: macOS build produces one bundle with both commands
`make publish-macos` SHALL build the UI bundle, run the unit tests and style checks, and produce one folder `crawler/dist/kouign-amann-macos-<semver>/` holding the `kouign-amann` and `kouign-amann-ui` executables and the files they share. It SHALL need no signing credentials.

#### Scenario: Build the macOS bundle
- **WHEN** a developer runs `make publish-macos` on an Apple Silicon Mac
- **THEN** `crawler/dist/kouign-amann-macos-<semver>/kouign-amann` and `crawler/dist/kouign-amann-macos-<semver>/kouign-amann-ui` exist and both run from that folder

#### Scenario: Tests fail
- **WHEN** the unit tests or style checks fail during `make publish-macos`
- **THEN** the command exits with a non-zero status and no new bundle is produced

### Requirement: macOS package file
`make package-macos` SHALL produce `packages/macos/kouign-amann-<semver>-arm64.pkg` from the bundle built by `make publish-macos` for the same version, and SHALL fail with a non-zero status when that bundle is missing.

#### Scenario: Package name
- **WHEN** a developer runs `make package-macos` after `make publish-macos` on the same commit
- **THEN** `packages/macos/kouign-amann-<semver>-arm64.pkg` exists

#### Scenario: Bundle missing
- **WHEN** a developer runs `make package-macos` and `crawler/dist/kouign-amann-macos-<semver>/` does not exist
- **THEN** the command exits with a non-zero status and names the missing folder

### Requirement: macOS package payload is clean
The macOS package SHALL contain only the bundle of the current build and the two command links. Files left over from an earlier packaging run SHALL NOT be included.

#### Scenario: Rebuild after a previous run
- **WHEN** a developer runs `make package-macos` twice with different bundles in between
- **THEN** the second package's file list (`pkgutil --payload-files`) contains no file that exists only in the first bundle

### Requirement: macOS package installs only on Apple Silicon
The macOS package SHALL refuse to install on a Mac that is not Apple Silicon (arm64).

#### Scenario: Install on an Intel Mac
- **WHEN** a user opens the package on an Intel Mac
- **THEN** the installer reports that the package cannot be installed on this computer and installs nothing

### Requirement: macOS package signing is optional
When `SIGN_APP_ID` is set, `make package-macos` SHALL sign every executable and library in the bundle with that identity, using the hardened runtime and a secure timestamp. When `SIGN_PKG_ID` is set, it SHALL sign the installer with that identity. A signing failure SHALL stop the build with a non-zero status.

#### Scenario: Signed bundle
- **WHEN** a developer runs `make package-macos SIGN_APP_ID="Developer ID Application: ..."`
- **THEN** `codesign --verify --strict` succeeds for both installed executables and every library in `/usr/local/lib/kouign-amann/`, and each reports the hardened runtime flag

#### Scenario: Signed installer
- **WHEN** a developer runs `make package-macos` with `SIGN_APP_ID` and `SIGN_PKG_ID` set to Developer ID identities
- **THEN** `pkgutil --check-signature` on the package reports a signature by the Developer ID Installer identity

#### Scenario: Unknown identity
- **WHEN** `SIGN_APP_ID` or `SIGN_PKG_ID` names an identity missing from the keychain
- **THEN** `make package-macos` exits with a non-zero status and no package is produced

### Requirement: Unsigned macOS package warns
When neither `SIGN_APP_ID` nor `SIGN_PKG_ID` is set, `make package-macos` SHALL still build the package, unsigned, and SHALL print a warning that it is not signed.

#### Scenario: No signing variables
- **WHEN** a developer runs `make package-macos` without signing variables
- **THEN** the package is built, the command exits with status 0, and its output contains a warning that the package is unsigned

### Requirement: macOS package notarization
When `NOTARY_PROFILE` is set, `make package-macos` SHALL submit the signed package to Apple's notary service, wait for the result, and staple the ticket to the package. It SHALL fail with a non-zero status when notarization is rejected, or when `NOTARY_PROFILE` is set without both `SIGN_APP_ID` and `SIGN_PKG_ID`.

#### Scenario: Notarized package
- **WHEN** a developer runs `make package-macos` with `SIGN_APP_ID`, `SIGN_PKG_ID` and `NOTARY_PROFILE` set
- **THEN** `xcrun stapler validate` succeeds on the package and `spctl --assess --type install` accepts it

#### Scenario: Notarization rejected
- **WHEN** Apple's notary service rejects the submission
- **THEN** `make package-macos` exits with a non-zero status and prints the notary log or the command to fetch it

#### Scenario: Notarization without signing
- **WHEN** a developer sets `NOTARY_PROFILE` but not both signing variables
- **THEN** `make package-macos` exits with a non-zero status before building, with a message naming the missing variables

### Requirement: macOS package replaces earlier installs
Installing the macOS package SHALL remove `kouign-amann` and `kouign-amann-ui` from `/opt/homebrew/bin` when they are regular files left by an earlier package. It SHALL leave them in place when they are symlinks, such as those Homebrew creates.

#### Scenario: Upgrade from an earlier package
- **WHEN** a user installs the package on a Mac where `/opt/homebrew/bin/kouign-amann` and `/opt/homebrew/bin/kouign-amann-ui` are regular files
- **THEN** both files are removed and running `kouign-amann` uses `/usr/local/bin/kouign-amann`

#### Scenario: Homebrew-managed command
- **WHEN** `/opt/homebrew/bin/kouign-amann` is a symlink
- **THEN** the installer leaves it unchanged
