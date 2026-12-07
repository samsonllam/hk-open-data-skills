#!/usr/bin/env python3
"""Offline lint for the skills in this repo. No network access, standard library only.

    python3 scripts/validate_skills.py

Checks every `hk-*/SKILL.md` for valid Agent Skills frontmatter, working relative
links, and that the README lists the skill. Also checks that the Claude Code plugin
manifests in `.claude-plugin/` list exactly the skills that exist, and that nothing else
in the repo would be loaded as part of the plugin.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
LINK_RE = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")
MAX_SKILL_LINES = 500  # keep SKILL.md small; move long tables to references/

# The repo root is the plugin root. Claude Code loads these default locations from a plugin
# without being told to, so a file here would reach, and could run for, every plugin user.
PLUGIN_AUTOLOAD = (
    "skills", "commands", "agents", "hooks", "output-styles", "workflows", "themes",
    "monitors", "bin", ".mcp.json", ".lsp.json", "package.json",
)
PLUGIN_KEYS = {
    "$schema", "name", "displayName", "description", "author", "homepage", "repository",
    "license", "keywords", "icon", "skills",
}
ENTRY_KEYS = {"name", "source", "category", "tags", "displayName"}


def frontmatter(text: str) -> dict[str, str] | None:
    if not text.startswith("---\n"):
        return None
    end = text.find("\n---", 4)
    if end == -1:
        return None
    fields: dict[str, str] = {}
    for line in text[4:end].splitlines():
        if ":" in line and not line.startswith((" ", "\t", "#")):
            key, value = line.split(":", 1)
            fields[key.strip()] = value.strip()
    return fields


def load_json(path: Path, errors: list[str]) -> dict | None:
    rel = path.relative_to(ROOT)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        errors.append(f"{rel}: missing")
        return None
    except json.JSONDecodeError as exc:
        errors.append(f"{rel}: invalid JSON ({exc})")
        return None
    if not isinstance(data, dict):
        errors.append(f"{rel}: must be a JSON object")
        return None
    return data


def is_text(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


def is_text_list(value: object) -> bool:
    return isinstance(value, list) and all(is_text(item) for item in value)


def check_plugin(skill_names: list[str], readme: str, errors: list[str]) -> None:
    """The repo root is one Claude Code plugin, listed by a marketplace in the same repo."""
    plugin = load_json(ROOT / ".claude-plugin" / "plugin.json", errors)
    market = load_json(ROOT / ".claude-plugin" / "marketplace.json", errors)
    if plugin is None or market is None:
        return

    for path in PLUGIN_AUTOLOAD:
        if (ROOT / path).exists():
            errors.append(f"{path}: the repo root is the plugin root, so Claude Code would load this for every plugin user")

    # A version pins the plugin: users would stop receiving corrections until it is changed.
    no_version = "do not set 'version'; without it users track the latest commit"

    for key in sorted(set(plugin) - PLUGIN_KEYS):
        if key == "version":
            errors.append(f"plugin.json: {no_version}")
        else:
            errors.append(f"plugin.json: unexpected key {key!r}; the plugin ships skills and metadata only")
    name = plugin.get("name")
    if not isinstance(name, str) or not NAME_RE.match(name):
        errors.append("plugin.json: 'name' must be lowercase letters, digits and hyphens")
    if not is_text(plugin.get("description")):
        errors.append("plugin.json: 'description' must be a non-empty string")
    author = plugin.get("author")
    if not isinstance(author, dict) or not is_text(author.get("name")):
        errors.append("plugin.json: 'author' must be an object with a name")
    if not is_text_list(plugin.get("keywords", [])):
        errors.append("plugin.json: 'keywords' must be a list of strings")

    listed = plugin.get("skills")
    if not isinstance(listed, list) or not all(isinstance(s, str) for s in listed):
        errors.append("plugin.json: 'skills' must be a list of paths such as './hk-weather'")
    else:
        expected = [f"./{skill}" for skill in skill_names]
        for path in sorted(set(expected) - set(listed)):
            errors.append(f"plugin.json: 'skills' is missing {path}")
        for path in sorted(set(listed) - set(expected)):
            errors.append(f"plugin.json: 'skills' lists {path}; expected a skill directory written as './hk-<topic>'")
        if len(listed) != len(set(listed)):
            errors.append("plugin.json: 'skills' has duplicate entries")

    market_name = market.get("name")
    if not isinstance(market_name, str) or not NAME_RE.match(market_name):
        errors.append("marketplace.json: 'name' must be lowercase letters, digits and hyphens")
    owner = market.get("owner")
    if not isinstance(owner, dict) or not is_text(owner.get("name")):
        errors.append("marketplace.json: 'owner' must be an object with a name")

    entries = market.get("plugins")
    if not isinstance(entries, list) or len(entries) != 1:
        errors.append("marketplace.json: 'plugins' must hold exactly one entry")
        entries = []
    elif not isinstance(entries[0], dict):
        errors.append("marketplace.json: the plugin entry must be an object")
        entries = []
    for entry in entries:
        # With a plugin.json present, anything else in the entry overrides it, is appended to it,
        # or stops the plugin loading.
        for key in sorted(set(entry) - ENTRY_KEYS):
            if key == "version":
                errors.append(f"marketplace.json plugin entry: {no_version}")
            else:
                errors.append(f"marketplace.json plugin entry: unexpected key {key!r}; put it in plugin.json")
        if entry.get("name") != name:
            errors.append("marketplace.json: the plugin entry name must equal the name in plugin.json")
        if entry.get("source") != "./":
            errors.append("marketplace.json: the plugin entry source must be './' (the repo root)")
        for key in ("category", "displayName"):
            if key in entry and not is_text(entry[key]):
                errors.append(f"marketplace.json plugin entry: {key!r} must be a non-empty string")
        if not is_text_list(entry.get("tags", [])):
            errors.append("marketplace.json plugin entry: 'tags' must be a list of strings")

    if isinstance(name, str) and isinstance(market_name, str):
        if f"plugin install {name}@{market_name}" not in readme:
            errors.append(f"README.md: missing the install line 'plugin install {name}@{market_name}'")


def main() -> int:
    errors: list[str] = []
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    skill_dirs = sorted(p for p in ROOT.iterdir() if p.is_dir() and p.name.startswith("hk-"))
    if not skill_dirs:
        errors.append("no hk-* skill directories found")
    check_plugin([d.name for d in skill_dirs], readme, errors)

    for d in skill_dirs:
        skill = d / "SKILL.md"
        if not skill.exists():
            errors.append(f"{d.name}: missing SKILL.md")
            continue
        text = skill.read_text(encoding="utf-8")
        fm = frontmatter(text)
        if fm is None:
            errors.append(f"{d.name}: SKILL.md must start with a --- frontmatter block")
            continue
        name, desc = fm.get("name", ""), fm.get("description", "")
        if name != d.name:
            errors.append(f"{d.name}: frontmatter name {name!r} must equal the directory name")
        if not NAME_RE.match(name) or len(name) > 64:
            errors.append(f"{d.name}: name must be lowercase letters, digits and hyphens, at most 64 characters")
        if not desc:
            errors.append(f"{d.name}: description is empty")
        elif len(desc) > 1024:
            errors.append(f"{d.name}: description is {len(desc)} characters (limit 1024)")
        elif "Use when" not in desc:
            errors.append(f"{d.name}: description should say when to use the skill ('Use when ...')")
        if fm.get("license") != "MIT":
            errors.append(f"{d.name}: frontmatter should carry 'license: MIT'")
        lines = text.count("\n") + 1
        if lines > MAX_SKILL_LINES:
            errors.append(f"{d.name}: SKILL.md is {lines} lines (limit {MAX_SKILL_LINES}); move detail into references/")
        if f"`{d.name}`" not in readme and f"**{d.name}**" not in readme:
            errors.append(f"{d.name}: not listed in README.md")

        for md in sorted(d.rglob("*.md")):
            body = md.read_text(encoding="utf-8")
            if "\t" in body:
                errors.append(f"{md.relative_to(ROOT)}: contains tab characters")
            for target in LINK_RE.findall(body):
                if re.match(r"[a-z]+:", target) or target.startswith("#"):
                    continue
                if not (md.parent / target.split("#", 1)[0]).exists():
                    errors.append(f"{md.relative_to(ROOT)}: broken relative link {target}")

    for err in errors:
        print(f"ERROR  {err}")
    print(f"{len(skill_dirs)} skills checked, {len(errors)} problem(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
