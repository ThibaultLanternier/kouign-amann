#!/bin/bash
# Builds the macOS installer from the bundle made by `make publish-macos`.
#
# usage: build-pkg.sh <semver> <bundle dir> <output dir>
#
# Optional environment variables:
#   SIGN_APP_ID     "Developer ID Application: ..." identity (or its SHA-1):
#                   signs every executable and library in the bundle
#   SIGN_PKG_ID     "Developer ID Installer: ..." identity (or its SHA-1):
#                   signs the installer
#   NOTARY_PROFILE  notarytool keychain profile: notarizes and staples the
#                   installer (needs both identities)
#
# Without any identity the package is built unsigned and a warning is printed.
set -euo pipefail

if [ $# -ne 3 ]; then
    echo "usage: $0 <semver> <bundle dir> <output dir>" >&2
    exit 2
fi

semver=$1
bundle=${2%/}
out_dir=${3%/}

SIGN_APP_ID=${SIGN_APP_ID:-}
SIGN_PKG_ID=${SIGN_PKG_ID:-}
NOTARY_PROFILE=${NOTARY_PROFILE:-}

here=$(cd "$(dirname "$0")" && pwd)
identifier=com.kouign-amann
staging="$here/build"
root="$staging/root"
lib_dir="$root/usr/local/lib/kouign-amann"
component="$staging/kouign-amann-component.pkg"
pkg="$out_dir/kouign-amann-$semver-arm64.pkg"
executables=(kouign-amann kouign-amann-ui)

die() {
    echo "error: $*" >&2
    exit 1
}

warn() {
    echo "WARNING: $*" >&2
}

step() {
    echo "==> $*"
}

unsigned_warnings() {
    if [ -z "$SIGN_APP_ID" ]; then
        warn "the executables are NOT signed (set SIGN_APP_ID to sign them)"
    fi
    if [ -z "$SIGN_PKG_ID" ]; then
        warn "the installer is NOT signed (set SIGN_PKG_ID to sign it)"
    fi
}

# A failed build leaves no package behind
cleanup_on_failure() {
    local rc=$?
    if [ $rc -ne 0 ]; then
        rm -f "$pkg"
    fi
    exit $rc
}
trap cleanup_on_failure EXIT

# Prints the Mach-O files under a folder, one per line
macho_files() {
    find "$1" -type f -print0 | while IFS= read -r -d '' f; do
        if file -b "$f" | grep -q '^Mach-O'; then
            echo "$f"
        fi
    done
}

# --- 1. Check the variables before doing any work --------------------------

if [ -n "$NOTARY_PROFILE" ]; then
    missing=()
    if [ -z "$SIGN_APP_ID" ]; then missing+=(SIGN_APP_ID); fi
    if [ -z "$SIGN_PKG_ID" ]; then missing+=(SIGN_PKG_ID); fi
    if [ ${#missing[@]} -gt 0 ]; then
        die "NOTARY_PROFILE needs a signed package, also set: ${missing[*]}"
    fi
fi

if [ -n "$SIGN_APP_ID" ] &&
    ! security find-identity -v -p codesigning | grep -qF -- "$SIGN_APP_ID"; then
    die "signing identity not found in the keychain: $SIGN_APP_ID"
fi

if [ -n "$SIGN_PKG_ID" ] &&
    ! security find-identity -v -p basic | grep -qF -- "$SIGN_PKG_ID"; then
    die "installer signing identity not found in the keychain: $SIGN_PKG_ID"
fi

unsigned_warnings

# --- 2. Check the bundle ------------------------------------------------------

if [ ! -d "$bundle" ]; then
    die "bundle not found: $bundle (run 'make publish-macos' first, on the same commit)"
fi
for exe in "${executables[@]}"; do
    [ -x "$bundle/$exe" ] || die "$bundle/$exe is missing or not executable"
done

# --- 3. Fresh staging folder --------------------------------------------------

step "Staging the bundle in $staging"
rm -rf "$staging"
mkdir -p "$root/usr/local/lib" "$root/usr/local/bin"
ditto "$bundle" "$lib_dir"
# Extended attributes (quarantine, Finder info) make codesign fail
xattr -cr "$lib_dir"
for exe in "${executables[@]}"; do
    ln -s "../lib/kouign-amann/$exe" "$root/usr/local/bin/$exe"
done

# --- 4. Sign the bundle, inside-out -------------------------------------------

if [ -n "$SIGN_APP_ID" ]; then
    step "Signing the libraries with: $SIGN_APP_ID"
    libraries=()
    while IFS= read -r f; do
        libraries+=("$f")
    done < <(macho_files "$lib_dir/_internal" | awk -F/ '{ print NF "\t" $0 }' | sort -rn | cut -f2-)

    for f in "${libraries[@]}"; do
        codesign --force --options runtime --timestamp --sign "$SIGN_APP_ID" "$f"
    done

    step "Signing the executables"
    for exe in "${executables[@]}"; do
        codesign --force --options runtime --timestamp \
            --entitlements "$here/entitlements.plist" \
            --sign "$SIGN_APP_ID" "$lib_dir/$exe"
    done

    step "Verifying the signatures"
    for f in "${libraries[@]}" "${executables[@]/#/$lib_dir/}"; do
        codesign --verify --strict "$f" || die "signature check failed: $f"
    done
    echo "${#libraries[@]} libraries and ${#executables[@]} executables signed"
fi

# --- 5. Minimum macOS version -------------------------------------------------

min_macos=$(macho_files "$lib_dir" | while IFS= read -r f; do
    vtool -show-build "$f" 2>/dev/null | awk '$1 == "minos" { print $2; exit }'
done | sort -V | tail -1)
[ -n "$min_macos" ] || die "could not read the minimum macOS version from the bundle"
step "Minimum macOS version: $min_macos"

# --- 6. Build the installer ---------------------------------------------------

step "Building the component package"
pkgbuild --root "$root" \
    --install-location / \
    --identifier "$identifier" \
    --version "$semver" \
    --scripts "$here/scripts" \
    "$component"

sed -e "s/@VERSION@/$semver/g" -e "s/@MIN_MACOS@/$min_macos/g" \
    "$here/distribution.xml" >"$staging/distribution.xml"

product_sign=()
if [ -n "$SIGN_PKG_ID" ]; then
    product_sign=(--sign "$SIGN_PKG_ID" --timestamp)
fi

step "Building $pkg"
mkdir -p "$out_dir"
rm -f "$pkg"
productbuild --distribution "$staging/distribution.xml" \
    --package-path "$staging" \
    ${product_sign[@]+"${product_sign[@]}"} \
    "$pkg"

if [ -n "$SIGN_PKG_ID" ]; then
    pkgutil --check-signature "$pkg"
fi

# --- 7. Notarize --------------------------------------------------------------

if [ -n "$NOTARY_PROFILE" ]; then
    step "Notarizing with profile $NOTARY_PROFILE (this can take a few minutes)"
    result="$staging/notary-result.json"
    xcrun notarytool submit "$pkg" --keychain-profile "$NOTARY_PROFILE" \
        --wait --output-format json >"$result" || true
    status=$(plutil -extract status raw "$result" 2>/dev/null || echo "unknown")
    submission=$(plutil -extract id raw "$result" 2>/dev/null || echo "")
    if [ "$status" != "Accepted" ]; then
        cat "$result" >&2 || true
        if [ -n "$submission" ]; then
            echo "Notary log:" >&2
            xcrun notarytool log "$submission" --keychain-profile "$NOTARY_PROFILE" >&2 || true
        fi
        die "notarization failed with status: $status"
    fi

    step "Stapling the notarization ticket"
    xcrun stapler staple "$pkg"
    xcrun stapler validate "$pkg"
fi

step "Done: $pkg"
unsigned_warnings
