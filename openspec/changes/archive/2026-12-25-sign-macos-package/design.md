# Design

## Context

See proposal.md (Why). Current state of the macOS build, all in `crawler/Makefile`:

- `publish-macos` and `publish-ui-macos` each run PyInstaller in onefile mode (`-F`), with all options on the command line and `--specpath spec`. The generated `.spec` files are not committed (`*.spec` is in the root `.gitignore`).
- `package-macos` copies the two executables into `packages/macos/kouign-amann/` (never emptied) and runs a single `pkgbuild` targeting `/opt/homebrew/bin`. Nothing is signed.
- The server finds the UI through `sys._MEIPASS / "ui_dist"` when frozen (`crawler/server.py:438`). In onedir mode `_MEIPASS` points to the bundle's `_internal/` folder, so this keeps working.
- Build environment: Apple Silicon Mac, pipenv Python 3.12 (arm64), PyInstaller 6.17. Several dependencies contain compiled code (`pillow`, `aiohttp`, and `numpy`, `scipy`, `PyWavelets` through `imagehash`).
- Builds and signing run by hand on the maintainer's Mac. CI only runs tests on Ubuntu.

## Goals / Non-Goals

**Goals:**
- A notarized, stapled `.pkg` that installs on Apple Silicon without Gatekeeper warnings.
- The same targets build an unsigned package when no credentials are available.
- Credentials never appear in the repo; the targets can later be called from a CI job that imports a keychain.

**Non-Goals:**
- Signing in CI, keychain import, App Store Connect API keys.
- Intel or universal2 builds.
- An uninstaller (the README documents manual removal).
- Changes to the Linux targets or the Debian package.

## Decisions

### 1. One onedir bundle from a committed spec file

A committed spec, `crawler/kouign-amann-macos.spec`, defines two `Analysis`/`EXE` pairs (`kouign-amann.py` and `kouign-amann-ui.py`) collected into a single `COLLECT` named `kouign-amann-macos-<semver>`. The UI data (`ui_dist`) and the uvicorn hidden imports are added to the UI analysis. The version is passed in through an environment variable read by the spec, so the Makefile stays the single source of `SEMVER_APP`. The root `.gitignore` gets an exception for this file.

`publish-macos` becomes: `build-ui`, `test-unit`, `style-check`, then `pyinstaller --clean --noconfirm crawler/kouign-amann-macos.spec`. `publish-ui-macos` is removed.

- *Why onedir:* nothing is unpacked to a temp folder at launch, so the hardened runtime normally needs no entitlements, every Mach-O file is signed in place, and the UI server starts faster.
- *Why one shared bundle:* both commands share Python and most libraries; one bundle means one copy to ship and sign.
- *Alternatives:* two separate onedir bundles (twice the size and signing work); keeping onefile (needs looser entitlements, slower startup, notarization less reliable).

### 2. Signing and packaging in a script, called by `package-macos`

The packaging logic moves to `packages/macos/build-pkg.sh`, called by `make package-macos` with the semver, bundle path and output path as arguments, and `SIGN_APP_ID`, `SIGN_PKG_ID` and `NOTARY_PROFILE` passed through from make variables or the environment. Steps:

1. Check the variables: `NOTARY_PROFILE` without both signing identities is an error, before any work. Without any signing identity, print a warning and continue unsigned.
2. Check that `crawler/dist/kouign-amann-macos-<semver>/` exists.
3. Recreate an empty staging folder (`packages/macos/build/`) holding `root/usr/local/lib/kouign-amann/` (a copy of the bundle) and `root/usr/local/bin/` with relative symlinks `../lib/kouign-amann/kouign-amann` and `../lib/kouign-amann/kouign-amann-ui`.
4. If `SIGN_APP_ID` is set, sign inside-out in the staging copy: every Mach-O file under `_internal/` (found with `file`, not by extension), then the two executables, each with `codesign --force --options runtime --timestamp --sign "$SIGN_APP_ID"`, plus `--entitlements packages/macos/entitlements.plist` on the executables. Then `codesign --verify --strict` on the executables.
5. `pkgbuild --root <staging>/root --install-location / --identifier com.kouign-amann --version <semver> --scripts packages/macos/scripts` to a component package.
6. `productbuild --distribution` with a distribution file generated from `packages/macos/distribution.xml` (version filled in), adding `--sign "$SIGN_PKG_ID"` when set, writing `packages/macos/kouign-amann-<semver>-arm64.pkg`.
7. If `NOTARY_PROFILE` is set: `xcrun notarytool submit --keychain-profile "$NOTARY_PROFILE" --wait`; on a status other than `Accepted`, print `notarytool log <id>` output and fail; then `xcrun stapler staple` and `stapler validate`.

The script runs with `set -euo pipefail`, so any failing step stops the build.

- *Why a script over Makefile recipes:* conditionals, loops over Mach-O files and error handling read badly in make; a script can also be called directly from CI later.
- *Why sign in staging, not in `dist/`:* `dist/` stays a credential-free build output, and re-running packaging with different identities never sees an already-signed copy.
- *Why an explicit signing pass over PyInstaller's `codesign_identity`:* PyInstaller would sign during `publish-macos`, which then needs credentials, and it does not let us control timestamp and verification steps as directly.
- *Why three separate variables:* the Application and Installer identities are different certificates; notarization is a separate, slower, network step that can be skipped for local test builds.

### 3. Distribution file for arm64 and a minimum macOS version

`packages/macos/distribution.xml` sets `hostArchitectures="arm64"` and an `os-version` minimum, with a title. `productbuild` is used even for unsigned builds, so signed and unsigned packages have the same structure.

- *Alternative:* plain `pkgbuild` only. It cannot restrict the architecture or show a title.

### 4. `postinstall` cleans up earlier installs

`packages/macos/scripts/postinstall` removes `/opt/homebrew/bin/kouign-amann` and `/opt/homebrew/bin/kouign-amann-ui` only when each is a regular file (`[ -f "$p" ] && [ ! -L "$p" ]`), and always exits 0 so a cleanup problem never fails the install. The package keeps identifier `com.kouign-amann`, so the install receipt is replaced rather than duplicated.

### 5. Entitlements start empty

`packages/macos/entitlements.plist` is an empty dict. An entitlement is added only if a launch test of the signed bundle, or notarization, shows one is needed (for example `com.apple.security.cs.disable-library-validation`), and the reason is recorded next to it in the README.

## Risks / Trade-offs

- [The PyInstaller bootloader may not find `_internal/` when started through the `/usr/local/bin` symlink] → PyInstaller 6 resolves the executable's real path; a task verifies both commands start through the symlinks, including `kouign-amann-ui` serving `/`. Fallback: small wrapper scripts in `/usr/local/bin` that `exec` the real executable.
- [A compiled wheel ships a library that refuses to load under the hardened runtime] → test-launch the signed staging bundle before notarizing; add the smallest entitlement that fixes it (decision 5).
- [Notarization rejects a file the `file`-based scan missed] → the notary log lists each unsigned file; the script prints it on failure.
- [Users upgrading keep `/opt/homebrew/bin` earlier in `PATH`] → `postinstall` removes the old regular files, so the shell finds `/usr/local/bin` next; the README tells users to run `hash -r` or open a new terminal.
- [Developer ID private keys exist only on one Mac] → README tells the maintainer to export them as `.p12` backups.
- [Building on a recent macOS raises the binaries' minimum macOS version] → the minimum in the distribution file must match the bundle (open question below).

## Migration Plan

- Users of earlier packages: install the new package; commands move to `/usr/local/bin` and the old copies are removed. Rollback: install the previous `.pkg`, which writes to `/opt/homebrew/bin` again (the new files in `/usr/local` stay until removed by hand).
- Maintainer: create the Developer ID Application and Installer certificates and a notary profile once (README), then run `make publish-macos` and `make package-macos SIGN_APP_ID=... SIGN_PKG_ID=... NOTARY_PROFILE=...`.

## Resolved Questions

- Minimum macOS version for the distribution file. First real build (2026-12-25, pyenv Python 3.12.16 compiled on macOS 26.5): the highest `minos` is **26.5**. It comes from `libpython3.12.dylib`, Python's `lib-dynload` modules and the Homebrew libraries Python links to (`libssl`, `libcrypto`, `libintl`, `libreadline`); the wheels need at most 14.0 (numpy/scipy). `build-pkg.sh` computes this value at packaging time (highest `minos` from `vtool -show-build` across the bundle's Mach-O files) and writes it into the distribution file, so the installer always matches the binaries. To support older macOS versions, build with a Python that targets an older release (e.g. the python.org installer); the floor then becomes 14.0.
