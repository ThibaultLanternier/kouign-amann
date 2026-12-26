# -*- mode: python ; coding: utf-8 -*-
# PyInstaller spec for the macOS build: one onedir bundle holding both
# commands (kouign-amann and kouign-amann-ui) and the files they share.
#
# Built by `make publish-macos`, which sets KA_SEMVER. Signing is done later,
# by `make package-macos`, on a copy of the bundle.
import os

semver = os.environ.get("KA_SEMVER")
if not semver:
    raise SystemExit("KA_SEMVER is not set, run this spec through `make publish-macos`")

ui_dist = os.path.join(SPECPATH, "ui_dist")
if not os.path.isfile(os.path.join(ui_dist, "index.html")):
    raise SystemExit(f"{ui_dist}/index.html is missing, run `make build-ui` first")

# uvicorn loads its implementations from strings, PyInstaller can't detect them
uvicorn_hidden_imports = [
    "uvicorn.logging",
    "uvicorn.loops.auto",
    "uvicorn.protocols.http.auto",
    "uvicorn.protocols.websockets.auto",
    "uvicorn.lifespan.on",
]

cli_analysis = Analysis(
    [os.path.join(SPECPATH, "kouign-amann.py")],
    pathex=[SPECPATH],
)

ui_analysis = Analysis(
    [os.path.join(SPECPATH, "kouign-amann-ui.py")],
    pathex=[SPECPATH],
    datas=[(ui_dist, "ui_dist")],
    hiddenimports=uvicorn_hidden_imports,
)


def executable(analysis, name):
    return EXE(
        PYZ(analysis.pure),
        analysis.scripts,
        [],
        exclude_binaries=True,
        name=name,
        console=True,
        upx=False,
        target_arch="arm64",
        # Signed by packages/macos/build-pkg.sh, not here
        codesign_identity=None,
        entitlements_file=None,
    )


cli_exe = executable(cli_analysis, "kouign-amann")
ui_exe = executable(ui_analysis, "kouign-amann-ui")

coll = COLLECT(
    cli_exe,
    cli_analysis.binaries,
    cli_analysis.datas,
    ui_exe,
    ui_analysis.binaries,
    ui_analysis.datas,
    upx=False,
    name=f"kouign-amann-macos-{semver}",
)
