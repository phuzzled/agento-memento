VENV ?= .venv
PYTHON ?= python3
PIP := $(VENV)/bin/pip
PY := $(VENV)/bin/python

.PHONY: setup setup-dev chat serve test docker-build docker-run

setup:
	$(PYTHON) -m venv $(VENV)
	$(PIP) install --upgrade pip
	$(PIP) install -e .

setup-dev:
	$(PYTHON) -m venv $(VENV)
	$(PIP) install --upgrade pip
	$(PIP) install -e '.[dev,api,openai]'

chat:
	$(PY) -m agento_memento.cli chat --db agento_memento.sqlite3

serve:
	$(PY) -m agento_memento.cli serve --db agento_memento.sqlite3 --host 0.0.0.0 --port 8080

test:
	$(PY) -m pytest -q

docker-build:
	docker build -t agento-memento:latest .

docker-run:
	docker run --rm -p 8080:8080 -v $(PWD)/data:/data agento-memento:latest
