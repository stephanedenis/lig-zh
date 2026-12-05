PY ?= .venv/bin/python
NODE ?= node

.PHONY: build data glosses font test check site user-font clean

build: data glosses font

data:
	$(PY) tools/build_data.py

glosses:
	$(PY) tools/build_glosses.py

font:
	$(PY) tools/build_font.py

test: build
	$(PY) -m pytest -q
	-$(NODE) --check web/app.js

check: test

site:
	$(PY) -m http.server 8000

user-font:
	tools/install-user-font.sh

clean:
	rm -f dist/lexicon.json dist/fonts.css dist/LigZH*.ttf dist/LigZH*.woff2
