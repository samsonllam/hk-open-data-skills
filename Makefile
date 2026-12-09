.PHONY: test lint plugin check stations tables

# Offline checks. Needs Python 3.9+; `lint` also needs ruff (https://docs.astral.sh/ruff/).
test:
	python3 scripts/validate_skills.py
	python3 -m py_compile scripts/*.py

lint:
	ruff check scripts

# Official check of the plugin manifests. Needs Claude Code (https://code.claude.com/docs).
# The "no version" warning is expected.
plugin:
	claude plugin validate .

# Live contract check against the Hong Kong APIs (takes a few minutes).
check:
	python3 scripts/check_endpoints.py

# Regenerate the MTR and Light Rail station tables.
stations:
	python3 scripts/gen_stations.py

# Regenerate the other reference tables (the CSDI one takes about 4 minutes).
tables:
	python3 scripts/gen_journey_time.py
	python3 scripts/gen_ferry_routes.py
	python3 scripts/gen_weather_stations.py
	python3 scripts/gen_csdi_layers.py
