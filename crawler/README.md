# Kouign-Amann: building and packaging

This folder holds the Python application and its build. Run every `make`
command below from this folder (`crawler/`).

The build produces two programs:

- `kouign-amann`: the command line tool
- `kouign-amann-ui`: a local web server that serves the API and the web UI
  (on `http://127.0.0.1:8000/` by default)

## Prerequisites

- Python 3 with `pipenv`
- Node.js and Yarn 4, to build the web UI (Yarn is pinned with `packageManager`
  in `ui/kouign-amann-ui/package.json`)
- Linux: `dpkg-deb`, to build the `.deb`
- macOS: an Apple Silicon Mac with the Xcode command line tools
  (`xcode-select --install`), to build the `.pkg`. Signing it also needs the
  certificates described in [Signing the macOS package](#signing-the-macos-package)

If `yarn` is not found with a recent Node.js (which no longer ships corepack),
install it with `npm install -g corepack && corepack enable`.

Set up the Python environment once:

```
make init
```

This installs the dependencies, PyInstaller included, and opens a
`pipenv shell`. Run the build commands from that shell.

## Version numbers

The version is set by `APP_VERSION` in the `Makefile`. A suffix is added
depending on the current git branch:

| Branch       | Version             | Example                  |
|--------------|---------------------|--------------------------|
| `master`     | `<version>`         | `4.0.0`                  |
| `release/*`  | `<version>-rc.<hash>`    | `4.0.0-rc.1efbea6`  |
| `develop`    | `<version>-beta.<hash>`  | `4.0.0-beta.1efbea6`|
| other        | `<version>-alpha.<hash>` | `4.0.0-alpha.1efbea6` |

`<hash>` is the short hash of the current commit.

## Linux: build the `.deb`

```
make publish-linux
make publish-ui-linux
make package-deb
```

1. **`make publish-linux`** runs the unit tests and the lint and type checks,
   then uses PyInstaller to build the CLI as one standalone executable,
   with Python and all dependencies inside:
   `dist/kouign-amann-linux-<semver>`.
2. **`make publish-ui-linux`** builds the web UI (`make build-ui`), runs the
   same tests and checks, then builds the UI server with the web UI inside:
   `dist/kouign-amann-ui-linux-<semver>`.
3. **`make package-deb`** builds no code and runs no tests. It copies the two
   executables from `dist/` into a Debian package folder as
   `/usr/local/bin/kouign-amann` and `/usr/local/bin/kouign-amann-ui`, writes
   the package's `control` file from `../packages/debian/control-template`,
   and builds `../packages/debian/kouign-amann.deb`.

To install it:

```
sudo apt install ../packages/debian/kouign-amann.deb
```

## macOS: build the `.pkg`

```
make publish-macos
make package-macos           # unsigned, see below to sign it
```

1. **`make publish-macos`** builds the web UI, runs the unit tests and the
   lint and type checks, then uses PyInstaller (with the spec file
   `kouign-amann-macos.spec`) to build one folder holding both commands and
   the files they share:
   `dist/kouign-amann-macos-<semver>/` with `kouign-amann`, `kouign-amann-ui`
   and `_internal/`. It needs no certificate.
2. **`make package-macos`** builds no code and runs no tests. It runs
   `../packages/macos/build-pkg.sh`, which copies that folder into an empty
   staging folder (`../packages/macos/build/`), signs the copy if asked to,
   and builds `../packages/macos/kouign-amann-<semver>-arm64.pkg`.

The package installs the folder in `/usr/local/lib/kouign-amann/` and links
both commands into `/usr/local/bin`. It only installs on Apple Silicon Macs,
and on a macOS version at least as recent as the one the binaries need (the
script reads it from the binaries and prints it as "Minimum macOS version").
That version comes from the Python used to build: a Python compiled with pyenv
targets the macOS it was built on. To support older macOS versions, build with
the python.org installer's Python; the floor then becomes macOS 14 (set by the
numpy and scipy wheels).

Without signing variables, the package is unsigned and `make package-macos`
prints a warning. macOS will refuse to open an unsigned package that was
downloaded from the internet.

### Signing the macOS package

`make package-macos` takes three optional variables:

| Variable         | Value                                              | Effect |
|------------------|----------------------------------------------------|--------|
| `SIGN_APP_ID`    | `"Developer ID Application: <name> (<team id>)"`   | Signs every executable and library, with the hardened runtime and a secure timestamp |
| `SIGN_PKG_ID`    | `"Developer ID Installer: <name> (<team id>)"`     | Signs the `.pkg` |
| `NOTARY_PROFILE` | name of a `notarytool` keychain profile            | Sends the signed `.pkg` to Apple for notarization, waits for the result and staples the ticket to it. Needs both identities |

An identity can also be given by its SHA-1 hash, as listed by
`security find-identity -v`. A full release build:

```
make publish-macos
make package-macos \
  SIGN_APP_ID="Developer ID Application: <name> (<team id>)" \
  SIGN_PKG_ID="Developer ID Installer: <name> (<team id>)" \
  NOTARY_PROFILE=kouign-amann-notary
```

To avoid typing them each time, copy `signing.env.sample` to `signing.env`
(gitignored, never commit it), fill it in, and pass `SIGN=true`:

```
make publish-macos
make package-macos SIGN=true
```

`SIGN=true` fails if `signing.env` is missing or lacks `SIGN_APP_ID` or
`SIGN_PKG_ID`. A variable given on the command line wins over `signing.env`.

Notarization usually takes a few minutes. If Apple rejects the package, the
script prints the notary log, which lists the files at fault, and leaves no
package behind.

#### One-time setup

This needs a paid Apple Developer Program membership. On a team account, only
the Account Holder can create Developer ID certificates.

1. **Create the two certificates**, in the login keychain. In Xcode:
   **Settings > Accounts >** your team **> Manage Certificates > +**, once for
   **Developer ID Application** and once for **Developer ID Installer**.
   Or on developer.apple.com, under **Certificates > + > Developer ID**,
   uploading a request made with Keychain Access (**Certificate Assistant >
   Request a Certificate From a Certificate Authority**, saved to disk, CA
   email left empty). When you double-click the downloaded `.cer`, keep the
   **login** keychain selected in Keychain Access.
2. **Check them**: `security find-identity -v` must list both, each exactly
   once. Two identities with the same name make `codesign` fail with
   "ambiguous": delete the extra one, or use the SHA-1 hash.
3. **Back them up.** In Keychain Access, under **login > My Certificates**,
   select both Developer ID certificates, choose **Export 2 items…** and save
   a `.p12` with a strong password somewhere safe. Apple never has the
   private keys: without this backup, losing the Mac means creating new
   certificates.
4. **Store the notary credentials.** Create an app-specific password at
   account.apple.com (**Sign-In and Security > App-Specific Passwords**), then:

   ```
   xcrun notarytool store-credentials kouign-amann-notary \
     --apple-id <your Apple ID email> --team-id <team id>
   ```

   It asks for the app-specific password and saves it in the keychain.

#### Checking a package

```
pkgutil --check-signature ../packages/macos/kouign-amann-<semver>-arm64.pkg   # installer signature
xcrun stapler validate ../packages/macos/kouign-amann-<semver>-arm64.pkg      # notarization ticket
spctl --assess --type install -vvv ../packages/macos/kouign-amann-<semver>-arm64.pkg
```

`spctl` must print `accepted` and `source=Notarized Developer ID`. After
installing, `codesign -dv /usr/local/lib/kouign-amann/kouign-amann` shows
`flags=0x10000(runtime)` and your team ID.

The executables are signed without entitlements. If a future dependency fails
to load under the hardened runtime, add the smallest entitlement that fixes it
to `../packages/macos/entitlements.plist` and note the reason here.

### Installing, upgrading and removing on macOS

```
sudo installer -pkg ../packages/macos/kouign-amann-<semver>-arm64.pkg -target /
```

Or double-click the `.pkg`. Earlier packages put the commands in
`/opt/homebrew/bin`; the new package removes those old copies (symlinks,
such as those Homebrew creates, are left alone). In a terminal that was
already open, run `hash -r` so the shell finds the commands in
`/usr/local/bin`.

To remove it:

```
sudo rm -rf /usr/local/lib/kouign-amann
sudo rm -f /usr/local/bin/kouign-amann /usr/local/bin/kouign-amann-ui
sudo pkgutil --forget com.kouign-amann
```

## Things to know

- **Build first, then package.** `package-deb` and `package-macos` don't build
  anything. They fail if the build output is missing from `dist/`.
- **Build and package from the same commit.** The build output names contain
  the commit hash. If you commit between the build and the packaging, the
  packaging looks for files with the new hash and doesn't find them.
- **The Debian package folder isn't cleaned.** Files from an earlier run stay
  in `../packages/debian/kouign-amann/` and end up in the next `.deb`. Delete
  that folder before a release build if you want to be sure. (The macOS
  package is always built from an empty staging folder.)
- **Old builds stay in `dist/`.** Each build adds new files next to the old
  ones. You can delete them at any time.

## Other commands

| Command            | What it does                                                    |
|--------------------|-----------------------------------------------------------------|
| `make test-unit`   | Runs the unit tests                                             |
| `make style`       | Formats the code and runs the linter and type checks            |
| `make style-check` | Runs the linter and type checks without changing any file       |
| `make build-ui`    | Builds the web UI into `ui_dist/` (ignored by git), where the server serves it from |

To run from source without building anything:

```
python kouign-amann.py --help     # CLI
python kouign-amann-ui.py         # server + UI (needs make build-ui first for the UI)
```
