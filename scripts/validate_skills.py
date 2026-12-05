#!/usr/bin/env python3
"""Offline lint for the skills in this repo. No network access, standard library only.

    python3 scripts/validate_skills.py

Checks every `hk-*/SKILL.md` for valid Agent Skills frontmatter, working relative
links, and that the README lists the skill.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
LINK_RE = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")
MAX_SKILL_LINES = 500  # keep SKILL.md small; move long tables to references/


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


def main() -> int:
    errors: list[str] = []
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    skill_dirs = sorted(p for p in ROOT.iterdir() if p.is_dir() and p.name.startswith("hk-"))
    if not skill_dirs:
        errors.append("no hk-* skill directories found")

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
