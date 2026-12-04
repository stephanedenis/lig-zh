PY ?= .venv/bin/python
NODE ?= node

.PHONY: build data font test check site clean

build: data font

data:
	$(PY) tools/build_data.py

font:
	$(PY) tools/build_font.py

test: build
	$(PY) -m pytest -q
	-$(NODE) --check web/app.js

check: test

site:
	$(PY) -m http.server 8000

clean:
	rm -f dist/lexicon.json dist/fonts.css dist/LigZH-Regular.ttf dist/LigZH-Regular.woff2 dist/LigZHPlain-Regular.ttf dist/LigZHPlain-Regular.woff2
