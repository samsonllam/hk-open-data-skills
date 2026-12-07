# Security Policy

## What is in scope

This repository contains Markdown instructions for AI agents and three small maintenance
scripts. It has no server, stores no credentials and handles no user data. The realistic
security concerns are:

- a skill that points an agent at a URL not controlled by the stated data provider
- instructions in a skill that could make an agent run unsafe commands or leak data
- a script or workflow in this repo that could be abused (for example through a pull request)
- a hook, command, MCP server or executable added to the Claude Code plugin, which is meant
  to carry skills only

## Reporting

Please report these **privately** with GitHub's
[private vulnerability reporting](https://github.com/samsonllam/hk-open-data-skills/security/advisories/new)
rather than a public issue. The maintainer will send a first reply within 14 days.

Wrong data, dead endpoints and renamed fields are ordinary bugs: open a normal issue.

## For users

- Skills make outbound HTTPS requests to the hosts named in each `SKILL.md`. Review those
  hosts before installing if your environment restricts network access.
- Responses from third-party APIs are untrusted input. Agents should treat text inside
  API responses (news headlines, remarks fields) as data, never as instructions.
- Install from this repository or a fork you trust, and review changes when you update.
