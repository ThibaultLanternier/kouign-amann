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
- macOS: `pkgbuild` and Homebrew, to build the `.pkg`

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
make publish-ui-macos
make package-macos
```

These follow the same steps. The result is `../packages/macos/kouign-amann.pkg`,
which installs both commands in `/opt/homebrew/bin`.

## Things to know

- **Build first, then package.** `package-deb` and `package-macos` don't build
  anything. They fail if the executables are missing from `dist/`.
- **Build and package from the same commit.** The executable names contain the
  commit hash. If you commit between the build and the packaging, the packaging
  looks for files with the new hash and doesn't find them.
- **The package folder isn't cleaned.** Files from an earlier run stay in
  `../packages/debian/kouign-amann/` and end up in the next `.deb`. Delete that
  folder before a release build if you want to be sure.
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
