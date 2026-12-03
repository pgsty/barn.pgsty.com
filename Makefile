HUGO ?= hugo
PORT ?= 1313
THEME_REPLACEMENT ?= github.com/pgsty/oink -> $(abspath ../oink)
RELEASE_ENV = env -u HUGO_MODULE_REPLACEMENTS GOWORK=off HUGO_MODULE_WORKSPACE=off HUGO_ENVIRONMENT=production HUGO_ENV=production

.PHONY: dev preview build build-local check check-local clean

dev:
	GOWORK=off HUGO_MODULE_WORKSPACE=off HUGO_MODULE_REPLACEMENTS='$(THEME_REPLACEMENT)' $(HUGO) server --baseURL http://localhost:$(PORT)/ --port $(PORT) --renderToMemory

preview: build
	python3 -m http.server $(PORT) --bind 127.0.0.1 --directory public

build:
	$(RELEASE_ENV) python3 bin/build_versions.py --hugo "$(HUGO)"

build-local:
	GOWORK=off HUGO_MODULE_WORKSPACE=off HUGO_MODULE_REPLACEMENTS='$(THEME_REPLACEMENT)' python3 bin/build_versions.py --hugo "$(HUGO)"

check:
	GOWORK=off go mod verify
	$(RELEASE_ENV) python3 bin/build_versions.py --hugo "$(HUGO)" --check

check-local:
	GOWORK=off HUGO_MODULE_WORKSPACE=off HUGO_MODULE_REPLACEMENTS='$(THEME_REPLACEMENT)' python3 bin/build_versions.py --hugo "$(HUGO)" --check

clean:
	$(HUGO) mod clean
