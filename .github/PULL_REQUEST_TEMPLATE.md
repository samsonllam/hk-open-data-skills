## What changed

<!-- Which skill, and what was wrong or missing. -->

## How it was verified

<!-- Paste the request you ran and the relevant part of the live response. Field names must come from a real response, not from memory. -->

## Checklist

- [ ] `python3 scripts/validate_skills.py` passes
- [ ] `python3 scripts/check_endpoints.py` passes (or the failures are unrelated and explained above)
- [ ] New endpoints or fields have a matching check in `scripts/check_endpoints.py`
- [ ] Generated reference tables were regenerated with their `scripts/gen_*.py` script, not edited by hand
- [ ] `CHANGELOG.md` updated
