.PHONY: test lint check stations

# Offline checks. Needs Python 3.9+; `lint` also needs ruff (https://docs.astral.sh/ruff/).
test:
	python3 scripts/validate_skills.py
	python3 -m py_compile scripts/*.py

lint:
	ruff check scripts

# Live contract check against the Hong Kong APIs (takes a few minutes).
check:
	python3 scripts/check_endpoints.py

# Regenerate the MTR and Light Rail station tables.
stations:
	python3 scripts/gen_stations.py
