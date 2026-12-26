include test.env

GIT_HASH = $(shell git rev-parse --short HEAD)
GIT_BRANCH = $(shell git rev-parse --symbolic-full-name --abbrev-ref HEAD)

APP_VERSION=4.0.0

UI_SRC_DIR = ../ui/kouign-amann-ui
UI_DIST_DIR = ui_dist

MACOS_PKG_DIR = ../packages/macos

# uvicorn loads its implementations from strings, PyInstaller can't detect them
UVICORN_HIDDEN_IMPORTS = \
	--hidden-import uvicorn.logging \
	--hidden-import uvicorn.loops.auto \
	--hidden-import uvicorn.protocols.http.auto \
	--hidden-import uvicorn.protocols.websockets.auto \
	--hidden-import uvicorn.lifespan.on

ifeq ($(GIT_BRANCH), develop)
	SEMVER_APP=$(APP_VERSION)-beta.$(GIT_HASH)
else ifeq ($(GIT_BRANCH), master)
	SEMVER_APP=$(APP_VERSION)
else ifeq ($(findstring release, $(GIT_BRANCH)), release)
	SEMVER_APP=$(APP_VERSION)-rc.$(GIT_HASH)
else
	SEMVER_APP=$(APP_VERSION)-alpha.$(GIT_HASH)
endif

init:
	pip install pipenv
	pipenv install --dev
	pipenv shell

style:
	black app/ tests/ kouign-amann.py
	isort **/*.py
	flake8 app/ tests/ kouign-amann.py
	mypy --ignore-missing-imports kouign-amann.py tests/*.py

style-check:
	flake8 app/ tests/ kouign-amann.py
	mypy --ignore-missing-imports kouign-amann.py tests/*.py

test-unit:
	python -m unittest discover tests -v

# Build the web UI as a static export and copy it where server.py serves it from.
# NEXT_PUBLIC_API_BASE_URL is unset so the bundle calls the API on its own origin.
build-ui:
	cd $(UI_SRC_DIR) && env -u NEXT_PUBLIC_API_BASE_URL yarn install --immutable
	cd $(UI_SRC_DIR) && env -u NEXT_PUBLIC_API_BASE_URL yarn build
	rm -rf $(UI_DIST_DIR)
	cp -r $(UI_SRC_DIR)/out $(UI_DIST_DIR)

test-integration:
	python -m unittest discover integration-tests -v

publish-linux: test-unit style-check
	pyinstaller --name kouign-amann-linux-$(SEMVER_APP) -F --clean ./kouign-amann.py

publish-ui-linux: build-ui test-unit style-check
	pyinstaller --name kouign-amann-ui-linux-$(SEMVER_APP) -F --clean \
		--add-data "$(CURDIR)/$(UI_DIST_DIR):$(UI_DIST_DIR)" \
		$(UVICORN_HIDDEN_IMPORTS) ./kouign-amann-ui.py

publish-windows: test-unit
	pyinstaller --windowed -F --clean ./kouign-amann.py

# Builds one onedir bundle holding both commands:
# dist/kouign-amann-macos-<semver>/{kouign-amann,kouign-amann-ui,_internal/}
# Unsigned: `make package-macos` signs a copy of it.
publish-macos: build-ui test-unit style-check
	rm -rf dist/kouign-amann-macos-$(SEMVER_APP)
	KA_SEMVER=$(SEMVER_APP) pyinstaller --clean --noconfirm kouign-amann-macos.spec

package-deb:
	mkdir -p ../packages/debian/kouign-amann/usr/local/bin
	mkdir -p ../packages/debian/kouign-amann/DEBIAN
	cp ../packages/debian/control-template ../packages/debian/kouign-amann/DEBIAN/control
	sed -i 's/SEMVER/$(SEMVER_APP)/g' ../packages/debian/kouign-amann/DEBIAN/control
	cp dist/kouign-amann-linux-$(SEMVER_APP) ../packages/debian/kouign-amann/usr/local/bin/kouign-amann
	cp dist/kouign-amann-ui-linux-$(SEMVER_APP) ../packages/debian/kouign-amann/usr/local/bin/kouign-amann-ui
	dpkg-deb --build ../packages/debian/kouign-amann

# Builds ../packages/macos/kouign-amann-<semver>-arm64.pkg from the bundle made
# by `make publish-macos`. Signing and notarization are optional:
#   make package-macos SIGN=true
# loads SIGN_APP_ID, SIGN_PKG_ID and NOTARY_PROFILE from signing.env (copy
# signing.env.sample, never commit it). They can also be given directly:
#   make package-macos \
#     SIGN_APP_ID="Developer ID Application: <name> (<team id>)" \
#     SIGN_PKG_ID="Developer ID Installer: <name> (<team id>)" \
#     NOTARY_PROFILE=<notarytool keychain profile>
# Values given on the command line win over signing.env.
# Without them the package is built unsigned, with a warning.
SIGNING_ENV = signing.env

package-macos:
	@set -e; \
	if [ "$(SIGN)" = "true" ]; then \
		[ -f $(SIGNING_ENV) ] || { echo "error: $(SIGNING_ENV) not found, copy $(SIGNING_ENV).sample and fill it in" >&2; exit 1; }; \
		echo "==> Loading signing settings from $(SIGNING_ENV)"; \
		. ./$(SIGNING_ENV); \
	fi; \
	SIGN_APP_ID="$(or $(SIGN_APP_ID),$${SIGN_APP_ID:-})"; \
	SIGN_PKG_ID="$(or $(SIGN_PKG_ID),$${SIGN_PKG_ID:-})"; \
	NOTARY_PROFILE="$(or $(NOTARY_PROFILE),$${NOTARY_PROFILE:-})"; \
	if [ "$(SIGN)" = "true" ] && { [ -z "$$SIGN_APP_ID" ] || [ -z "$$SIGN_PKG_ID" ]; }; then \
		echo "error: SIGN=true needs SIGN_APP_ID and SIGN_PKG_ID in $(SIGNING_ENV)" >&2; exit 1; \
	fi; \
	export SIGN_APP_ID SIGN_PKG_ID NOTARY_PROFILE; \
	$(MACOS_PKG_DIR)/build-pkg.sh $(SEMVER_APP) dist/kouign-amann-macos-$(SEMVER_APP) $(MACOS_PKG_DIR)

clean:
	pipenv --rm
