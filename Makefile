PYTHON := .venv/bin/python
FIBRIN ?= $(or $(firstword $(wildcard wheels/fibrin-*.whl)),../fibrin)
EXAMPLE := bloodshot-python
SCRIPTS := $(EXAMPLE)/scripts
WHEEL := dist/bloodshot_python-0.1.0-cp311-abi3-linux_x86_64.whl
SOURCES := $(shell find $(EXAMPLE) -type f \( -name '*.blood' -o -name '*.py' -o -name '*.toml' -o -name '*.md' -o -name '*.txt' -o -name '*.sh' -o -name '*.json' \))
FIBRIN_INPUTS := $(wildcard $(FIBRIN)/*.toml $(FIBRIN)/src/fibrin/*.py $(filter %.whl,$(FIBRIN)))

.DEFAULT_GOAL := help
.NOTPARALLEL:
.PHONY: help setup prepare build install demo movie check check-sdist benchmark benchmark-full showcase pulse package

help:
	@printf '%s\n' \
	   'make showcase     Build, test, render and benchmark Celadon' \
	   'make setup        Install tools and prepare pinned Bloodshot sources' \
	   'make demo         Build the extension and write dist/cup.png' \
	   'make movie        Export a two-second 1080p movie to dist/celadon.mp4' \
	   'make pulse        Verify the small borrowed-array example' \
	   'make benchmark    Compare the installed module and the release CLI' \
	   'make benchmark-full  Benchmark the full 1080p render' \
	   'make check        Test the public API and audit the wheel' \
	   'make check-sdist  Rebuild in isolation from the generated source archive' \
	   'make package      Bundle sources, sample outputs and both wheels'

.venv/.tools: pyproject.toml uv.lock Makefile $(FIBRIN_INPUTS)
	uv sync --frozen --inexact --python 3.14+gil
	uv pip install --python $(PYTHON) --reinstall-package fibrin "$(FIBRIN)"
	touch $@

.build/workspace/.ready: .venv/.tools $(SOURCES)
	$(PYTHON) $(SCRIPTS)/prepare.py
	touch $@

setup: .build/workspace/.ready

prepare: .venv/.tools
	$(PYTHON) $(SCRIPTS)/prepare.py
	touch .build/workspace/.ready

$(WHEEL): .build/workspace/.ready
	bash $(SCRIPTS)/build.sh wheel

build: $(WHEEL)

.venv/.bindings: $(WHEEL)
	uv pip install --python $(PYTHON) --reinstall-package bloodshot-python --no-index $(WHEEL)
	$(PYTHON) -I -c 'import bloodshot; assert bloodshot.frame_to_ns(57) == 950_000_000'
	touch $@

install: .venv/.bindings

.build/celadon: $(SCRIPTS)/build.sh $(SCRIPTS)/prepare.py | .build/workspace/.ready
	bash $(SCRIPTS)/build.sh cli

demo: install
	cd dist && "$(abspath $(PYTHON))" ../$(EXAMPLE)/examples/still.py

movie: install
	cd dist && "$(abspath $(PYTHON))" ../$(EXAMPLE)/examples/movie.py

check: install .build/celadon
	.venv/bin/ruff check $(EXAMPLE) pulse scripts
	.venv/bin/ruff format --check $(EXAMPLE) pulse scripts
	.venv/bin/twine check --strict dist/*.whl dist/*.tar.gz
	.venv/bin/abi3audit --strict $(WHEEL)
	env -u DISPLAY BLOODSHOT_TRACE=cpu BLOODSHOT_SPP=2 $(PYTHON) -m pytest -q

check-sdist: build
	bash $(SCRIPTS)/build.sh check-sdist

benchmark: install .build/celadon
	env -u DISPLAY $(PYTHON) $(EXAMPLE)/benchmarks/run.py --output dist/benchmark.json

benchmark-full: install .build/celadon
	env -u DISPLAY $(PYTHON) $(EXAMPLE)/benchmarks/run.py --case full --rounds 6 --output dist/benchmark-full.json

pulse: setup
	bash $(SCRIPTS)/build.sh pulse

showcase: check demo benchmark pulse

package: check pulse
	$(PYTHON) scripts/package.py "$(FIBRIN)" "$(WHEEL)"
