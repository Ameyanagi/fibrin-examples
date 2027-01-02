PYTHON := .venv/bin/python
FIBRIN ?= $(or $(firstword $(wildcard wheels/fibrin-*.whl)),../fibrin)
BLOOD ?= $(or $(wildcard $(abspath .build/bloodshot/.toolchain/blood-0.0.30-c28f09053/bin/blood)),blood)
EXAMPLE := bloodshot-python
SCRIPTS := $(EXAMPLE)/scripts
WHEEL := dist/bloodshot_python-0.1.0-cp311-abi3-linux_x86_64.whl
SOURCES := $(shell find $(EXAMPLE) -type f \( -name '*.blood' -o -name '*.py' -o -name '*.toml' -o -name '*.md' -o -name '*.txt' -o -name '*.sh' -o -name '*.json' \))
FIBRIN_INPUTS := $(wildcard $(FIBRIN)/*.toml $(FIBRIN)/src/fibrin/*.py $(filter %.whl,$(FIBRIN)))
FIBRIN_INPUTS += $(wildcard $(FIBRIN)/src/fibrin/verification/*.py $(FIBRIN)/src/fibrin/verification/*.blood)
FIBRIN_INPUTS += $(wildcard $(FIBRIN)/src/fibrin/native/*.[ch] $(FIBRIN)/src/fibrin/*/src/*.blood)

.DEFAULT_GOAL := help
.NOTPARALLEL:
.PHONY: help setup prepare build install demo movie check check-sdist check-consumers benchmark benchmark-full showcase pulse tickets verify-bloodshot package

help:
	@printf '%s\n' \
	   'make showcase     Build, test, render and benchmark Celadon' \
	   'make setup        Install tools and prepare pinned Bloodshot sources' \
	   'make demo         Build the extension and write dist/cup.png' \
	   'make movie        Export a two-second 1080p movie to dist/celadon.mp4' \
	   'make pulse        Verify the small borrowed-array example' \
	   'make tickets      Verify exception fields and replayable checks' \
	   'make verify-bloodshot  Compare the frame conversion with direct Blood calls' \
	   'make benchmark    Compare the installed module and the release CLI' \
	   'make benchmark-full  Benchmark the full 1080p render' \
	   'make check        Test the public API and audit the wheel' \
	   'make check-sdist  Rebuild in isolation from the generated source archive' \
	   'make check-consumers  Install Pulse and Tickets from source in a clean environment' \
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
	.venv/bin/ruff check $(EXAMPLE) pulse tickets scripts
	.venv/bin/ruff format --check $(EXAMPLE) pulse tickets scripts
	.venv/bin/twine check --strict dist/*.whl dist/*.tar.gz
	.venv/bin/abi3audit --strict $(WHEEL)
	env -u DISPLAY BLOODSHOT_TRACE=cpu BLOODSHOT_SPP=2 $(PYTHON) -m pytest -q

check-sdist: build
	bash $(SCRIPTS)/build.sh check-sdist

check-consumers: .venv/.tools
	BLOOD="$(BLOOD)" $(PYTHON) scripts/check_consumers.py

benchmark: install .build/celadon
	env -u DISPLAY $(PYTHON) $(EXAMPLE)/benchmarks/run.py --output dist/benchmark.json

benchmark-full: install .build/celadon
	env -u DISPLAY $(PYTHON) $(EXAMPLE)/benchmarks/run.py --case full --rounds 6 --output dist/benchmark-full.json

pulse tickets: .venv/.tools
	BLOOD="$(BLOOD)" VIRTUAL_ENV="$(abspath .venv)" $(PYTHON) -m fibrin verify $@ --engine both --bindings

verify-bloodshot: setup .build/celadon
	bash $(SCRIPTS)/build.sh verify

showcase: check demo benchmark pulse tickets verify-bloodshot

package: check pulse tickets
	$(PYTHON) scripts/package.py "$(FIBRIN)" "$(WHEEL)"
