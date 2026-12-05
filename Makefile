PYTHON ?= python3
PYTHONPATH := $(CURDIR)/src
PACKAGE_VERSION := $(shell PYTHONPATH=$(PYTHONPATH) $(PYTHON) -c 'from animtune.constants import VERSION; print(VERSION)')

.PHONY: all test schema jscheck extension-pack lint format deb clean

all: test schema jscheck

test: schema
	PYTHONPATH=$(PYTHONPATH) $(PYTHON) -m unittest discover -s tests -v

schema:
	glib-compile-schemas --strict --dry-run extension/schemas

jscheck:
	$(PYTHON) tests/check_js_syntax.py

extension-pack: schema
	glib-compile-schemas extension/schemas
	mkdir -p dist
	rm -f dist/animtune@syaaikoo.github.io.shell-extension.zip
	cd extension && zip -qr ../dist/animtune@syaaikoo.github.io.shell-extension.zip \
		metadata.json extension.js prefs.js schemas

lint:
	$(PYTHON) -m ruff check src tests
	$(PYTHON) -m black --check src tests

format:
	$(PYTHON) -m ruff check --fix src tests
	$(PYTHON) -m black src tests

deb: test
	./packaging/build-deb.sh

clean:
	rm -rf build dist .pytest_cache .ruff_cache
	find . -name '__pycache__' -type d -prune -exec rm -rf {} +
	find . -name '*.pyc' -delete
	rm -f extension/schemas/gschemas.compiled

print-version:
	@echo $(PACKAGE_VERSION)
