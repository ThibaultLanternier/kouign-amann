# Tasks

## 1. macOS onedir bundle

- [x] 1.1 Add `crawler/kouign-amann-macos.spec` (two analyses, one `COLLECT` named `kouign-amann-macos-<semver>` from an environment variable, `ui_dist` data and uvicorn hidden imports on the UI side) and a `!crawler/kouign-amann-macos.spec` exception in the root `.gitignore`; verify `git status` shows the spec as a new tracked file
- [x] 1.2 Rewrite `publish-macos` to run `build-ui`, `test-unit`, `style-check`, then PyInstaller on the spec; remove `publish-ui-macos`; verify `make publish-macos` produces `crawler/dist/kouign-amann-macos-<semver>/` with both executables, `./kouign-amann --help` works there, and `./kouign-amann-ui` serves the UI at `http://127.0.0.1:8000/`
- [x] 1.3 Read the highest `minos` across the bundle's Mach-O files and record it for the distribution file (design open question); verify the value is noted in design.md

## 2. Unsigned package

- [x] 2.1 Add `packages/macos/distribution.xml` (title, `hostArchitectures="arm64"`, minimum macOS from 1.3, version placeholder) and `packages/macos/scripts/postinstall` (removes regular files `kouign-amann` and `kouign-amann-ui` from `/opt/homebrew/bin`, leaves symlinks, always exits 0, executable bit set); verify with `xmllint --noout` and by running the postinstall against a temp folder holding one regular file and one symlink
- [x] 2.2 Add `packages/macos/build-pkg.sh`: variable checks, missing-bundle error, empty staging folder with the bundle in `usr/local/lib/kouign-amann` and relative symlinks in `usr/local/bin`, `pkgbuild` then `productbuild`, unsigned warning; output `packages/macos/kouign-amann-<semver>-arm64.pkg`; verify `make package-macos` with no variables exits 0, prints the warning, and `pkgutil --payload-files` lists only the bundle and the two links
- [x] 2.3 Rewrite `package-macos` in the Makefile to call the script, passing `SIGN_APP_ID`, `SIGN_PKG_ID`, `NOTARY_PROFILE`; update `packages/macos/.gitignore` for `build/` and `*.pkg`; verify `make package-macos` without a bundle fails and names the missing folder, and `NOTARY_PROFILE=x make package-macos` fails before building, naming the missing signing variables
- [x] 2.4 Install the unsigned package locally (`sudo installer -pkg ... -target /`); verify `/usr/local/bin/kouign-amann` and `kouign-amann-ui` are symlinks into `/usr/local/lib/kouign-amann/`, both commands run from a new shell, `kouign-amann-ui` serves `/`, and old regular files in `/opt/homebrew/bin` were removed

## 3. Signing and notarization

- [x] 3.1 Add `packages/macos/entitlements.plist` (empty dict) and the signing pass in `build-pkg.sh` (inside-out over Mach-O files found with `file`, hardened runtime, timestamp, `codesign --verify --strict`), plus `--sign` on `productbuild` when `SIGN_PKG_ID` is set; verify with a Developer ID build: `codesign -dv` shows `flags=0x10000(runtime)` on both executables, `pkgutil --check-signature` shows the Installer identity, and an unknown identity makes the command fail with no package left behind
- [x] 3.2 Launch-test the signed staging bundle (both commands, UI served); add an entitlement only if a launch fails, with the reason noted in the README; verify both commands start under the hardened runtime
- [x] 3.3 Add notarization to `build-pkg.sh` (`notarytool submit --wait`, print the log and fail unless `Accepted`, then `stapler staple` and `stapler validate`); verify a full signed build passes `xcrun stapler validate` and `spctl --assess --type install -vvv` reports `accepted` and `Notarized Developer ID`
- [x] 3.4 Install the notarized package on a Mac (or after downloading it so it carries the quarantine flag); verify the installer opens without a Gatekeeper warning and both commands run

## 4. Documentation

- [x] 4.1 Update `crawler/README.md`: prerequisites (Xcode command line tools, no Homebrew), new macOS steps, one-time certificate creation and `.p12` backup, `notarytool store-credentials`, the three variables, the unsigned warning, checking a package (`pkgutil --check-signature`, `spctl`, `stapler validate`), the new install location and manual removal (`rm` + `pkgutil --forget com.kouign-amann`), and the upgrade note about `hash -r`; remove the obsolete notes about the unpruned macOS staging folder; verify every command in the macOS section runs as written
- [x] 4.2 Update `CLAUDE.md` Makefile list: `publish-macos` builds both commands, `publish-ui-macos` removed, `package-macos` signing variables; verify no remaining mention of `publish-ui-macos` with `grep -rn publish-ui-macos --exclude-dir=openspec .`

## Workflow follow-up

- Archive the change once a notarized package has been installed successfully, syncing the `release-packaging` spec.
