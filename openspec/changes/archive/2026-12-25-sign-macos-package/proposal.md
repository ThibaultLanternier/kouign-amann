# Proposal

## Why

The macOS installer and the binaries inside it are not signed or notarized, so Gatekeeper blocks or warns about them. Installing into `/opt/homebrew/bin` was a workaround for that, and it ties the package to Homebrew and to Apple Silicon paths. With a Developer ID available, the package can be signed and notarized and installed in a standard location.

## What Changes

- The macOS build switches from two single-file executables to one PyInstaller onedir bundle holding both `kouign-amann` and `kouign-amann-ui`, built from a spec file committed to the repo.
- **BREAKING** (build): `make publish-macos` builds both commands; `make publish-ui-macos` is removed.
- **BREAKING** (install): the macOS package installs the bundle in `/usr/local/lib/kouign-amann/` with `kouign-amann` and `kouign-amann-ui` symlinked into `/usr/local/bin`, instead of copying them into `/opt/homebrew/bin`. Homebrew is no longer required.
- The package removes the old copies left in `/opt/homebrew/bin` by earlier versions, unless they are managed by Homebrew.
- `make package-macos` signs every executable and library in the bundle (hardened runtime, secure timestamp) when `SIGN_APP_ID` is set, signs the installer when `SIGN_PKG_ID` is set, and notarizes and staples it when `NOTARY_PROFILE` is also set.
- Without signing variables, `make package-macos` still builds an unsigned package and prints a warning.
- The package only installs on Apple Silicon (arm64) and its file name says so: `kouign-amann-<semver>-arm64.pkg`.
- The package is built from an empty staging folder every time.
- `crawler/README.md` and `CLAUDE.md` describe the certificate setup, the new variables and how to check a package.

Out of scope: signing in CI, Intel or universal builds, an uninstaller, and any change to the Linux build.

## Capabilities

### New Capabilities

_None._

### Modified Capabilities

- `release-packaging`: the macOS build target produces one bundle with both commands; the macOS installer installs into `/usr/local/lib/kouign-amann` with commands in `/usr/local/bin`; new requirements for optional signing and notarization, the arm64 restriction, cleanup of earlier installs and a clean package payload.

## Impact

- `crawler/Makefile`: `publish-macos`, `publish-ui-macos` (removed), `package-macos`
- New committed PyInstaller spec for the macOS bundle (the repo ignores `*.spec`, so it needs an exception)
- New files under `packages/macos/`: build script, `postinstall` script, distribution file, entitlements file; `packages/macos/.gitignore` updated for the new output name
- `crawler/README.md`, `CLAUDE.md`
- Build machine: Xcode command line tools (`codesign`, `pkgbuild`, `productbuild`, `notarytool`, `stapler`); Developer ID Application and Developer ID Installer certificates and a stored notary profile for signed builds
- Users upgrading from an earlier macOS package: commands move from `/opt/homebrew/bin` to `/usr/local/bin`
