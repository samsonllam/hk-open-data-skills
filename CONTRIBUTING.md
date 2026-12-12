# Contributing

Thanks for helping keep Hong Kong's open data easy for agents to use. 歡迎用中文或英文開 issue 同 PR。

The most valuable contributions are **corrections**: an endpoint that moved, a field that
was renamed, a station code that is wrong. Public APIs drift, and this project is only
useful while its documentation matches reality.

## Ground rules

1. **Verify against the live API.** Every endpoint, field name, parameter and example value
   in a skill must come from a real response you fetched or from the provider's official
   specification. Never write them from memory or from an AI model's recollection.
   An earlier version of this repo had a Light Rail stop table with 60 of 61 entries wrong
   for exactly that reason.
2. **No API keys.** Skills only use endpoints that work without registration.
3. **Official sources only.** Government departments, public bodies and the transport
   operators' own feeds. No scraping of pages that are not offered as data.
4. **Generated files stay generated.** A reference table that says "generated" at the top is
   written by one of the `scripts/gen_*.py` scripts (`hk-transport/references/*.md` by
   `scripts/gen_stations.py`, for example). Change the script, not the output.
5. **Every documented call gets a check.** If you add an endpoint or rely on a new field,
   add a matching assertion to `scripts/check_endpoints.py` so CI notices when it changes.

## Getting set up

You need Python 3.9 or newer and `curl`. There are no dependencies to install.

```bash
git clone https://github.com/samsonllam/hk-open-data-skills.git
cd hk-open-data-skills

python3 scripts/validate_skills.py      # offline lint
python3 scripts/check_endpoints.py      # live contract check (takes a few minutes)
python3 scripts/check_endpoints.py --only hk-weather --no-docs   # one skill, faster
```

`make test` runs the offline checks and `make check` the live one. `make stations` and
`make tables` regenerate the reference tables. CI also lints the scripts
with [ruff](https://docs.astral.sh/ruff/); if you have it installed, run `make lint`.
CI also runs `claude plugin validate .` on the plugin manifests; with Claude Code installed,
`make plugin` does the same. Its "no version" warning is expected.

`check_endpoints.py` reports three outcomes:

- `PASS` — the API matches the documentation
- `FAIL` — the API answered differently, or the host/path is gone. This needs a fix
- `SKIP` — the host could not be reached from your network. Some Hong Kong services
  rate-limit or block overseas addresses; a `SKIP` is not a documentation bug

With `--strict` each `SKIP` is tried once more after a minute, and one that is still
unreachable fails the run. The weekly CI run uses it, so a provider that starts refusing
every request opens a drift issue; pull request runs do not.

To try a skill locally with Claude Code, link it into your skills directory:

```bash
ln -s "$PWD/hk-weather" ~/.claude/skills/hk-weather
```

Or load the whole repo as a plugin for one session, without installing anything:

```bash
claude --plugin-dir .
```

## Fixing a skill

1. Reproduce the problem with `curl` and keep the response.
2. Edit the `SKILL.md` (and `references/` if needed). Match the surrounding style.
3. Update or add the check in `scripts/check_endpoints.py`.
4. If the same endpoint is mentioned in `hk-open-data/SKILL.md`, fix it there too.
5. Add a line to `CHANGELOG.md` under "Unreleased".
6. Open a pull request and paste the request and response you used to verify.

## Adding a skill

Open a [new skill issue](https://github.com/samsonllam/hk-open-data-skills/issues/new/choose)
first so we can agree on scope. A skill is a folder named `hk-<topic>` containing:

```
hk-<topic>/
├── SKILL.md           # required
└── references/        # optional: long tables, full field lists
```

`SKILL.md` starts with frontmatter:

```yaml
---
name: hk-<topic>          # must equal the folder name
description: What it does. Use when the user asks about ... (max 1024 characters)
license: MIT
---
```

The `description` is what an agent reads to decide whether to load the skill, so name
the concrete things users ask about. Then, in the body:

- the endpoint(s), each with a `curl` example that works when pasted
- the response shape and what each field means, including units and time zones
- edge cases the agent will hit: empty results outside service hours, sentinel values
  such as `-1`, text where a number is expected, byte order marks
- short presentation guidance
- a link to the provider's specification where one exists

Keep `SKILL.md` under 500 lines and move long lookup tables into `references/`.
Add the skill to the table in `README.md`, to `hk-open-data/SKILL.md` and to the `skills`
list in `.claude-plugin/plugin.json`.

## Style

- English for instructions, with Chinese names where a Hong Kong user would expect them
  (station names, warning names). Use Traditional Chinese.
- State facts plainly. Do not hard-code counts that change ("541 car parks").
- Use placeholders in braces for parameters: `{STOP_ID}`. Use `$(date +%Y)` rather than a
  fixed year in examples.
- No tabs in Markdown files.

## Releases

Maintainers tag releases as `vMAJOR.MINOR.PATCH`:

- **patch** — corrections to existing skills
- **minor** — new skills, new endpoints or new documented fields
- **major** — a skill is renamed or removed

The Claude Code plugin (`.claude-plugin/`) deliberately has no `version`. Claude Code then
uses the commit as the version, so plugin users get every correction on their next update
instead of waiting for a tag. Do not add one. The other side of this: every commit on
`main` reaches plugin users as an update, including one that only touches docs or CI.

The repo root is the plugin root. Claude Code loads `skills/`, `commands/`, `agents/`,
`hooks/`, `bin/`, `.mcp.json` and similar default locations from a plugin without being
told to, so a file there would be installed for every plugin user. The plugin ships skills
only, and `validate_skills.py` fails if one of these paths appears.

## Licence of contributions

By contributing you agree that your contribution is licensed under the [MIT License](LICENSE).
