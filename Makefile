# OpenII ROM.  Python 3 (stdlib only) and Merlin32; MAME + your own apple2e
# ROM set for the MAME tier.  See docs/testing.md.
PY ?= python3

.PHONY: build verify test-unit test-contracts test-smoke test-smoke-sim test-cpu test-corpus report gate clean

build:
	$(PY) tools/build.py

# build checks + reproducibility + fault-injection self-tests
verify: build
	$(PY) -m unittest tests.unit.test_build -v

test-unit: build
	$(PY) -m unittest discover -s tests -t .

test-contracts: build
	$(PY) tools/contracts.py

test-smoke: build
	$(PY) tools/smoke.py

test-smoke-sim: build
	$(PY) tools/smoke.py --sim-only

test-cpu:
	$(PY) tools/cpu_conformance.py

test-corpus: build
	$(PY) tools/corpus.py run

report: build
	@$(PY) -c "import json; m=json.load(open('dist/build-manifest.json')); print(json.dumps({k: m[k] for k in ('files','bytes_used','bytes_fill','entries')}, indent=1))"
	@$(PY) tools/contracts.py | tail -1

gate:
	$(PY) tools/gate.py

clean:
	rm -rf build dist
