# CLAUDE.md — Awesome Claude Skills

This is a curated collection of Claude Skills — modular, reusable workflows that extend Claude's capabilities across Claude.ai, Claude Code, and the Claude API.

## Repository Structure

```
awesome-claude-skills/
├── <skill-name>/           # Each curated root-level skill
│   ├── SKILL.md            # Required: frontmatter + instructions
│   ├── scripts/            # Optional: Python/Bash scripts
│   ├── references/         # Optional: docs loaded into context as needed
│   └── assets/             # Optional: templates, images, fonts
├── composio-skills/        # 874 Composio toolkit automation skills
├── connect-apps-plugin/    # Plugin enabling Claude to act across 500+ apps
├── skill-creator/          # Meta-skill for creating new skills
├── README.md               # Skill catalog with links and descriptions
└── CONTRIBUTING.md         # Contribution guidelines
```

## Anatomy of a Skill

Every skill requires a `SKILL.md` with YAML frontmatter:

```markdown
---
name: skill-name
description: One-sentence description of what this skill does and when to use it.
---

# Skill Name

Instructions in imperative/verb-first style...
```

- `name`: lowercase with hyphens, matches the folder name
- `description`: determines when Claude auto-triggers this skill — be specific
- Instructions: use imperative/infinitive form ("To do X, run Y"), not second-person

## Creating a New Skill

Use the init script from `skill-creator/`:

```bash
python skill-creator/scripts/init_skill.py <skill-name> --path ./<skill-name>
```

Then:
1. Edit `SKILL.md` — fill in frontmatter and instructions
2. Add optional `scripts/`, `references/`, `assets/` as needed
3. Validate: `python skill-creator/scripts/quick_validate.py ./<skill-name>`
4. Package: `python skill-creator/scripts/package_skill.py ./<skill-name>`
5. Add an entry to `README.md` in the correct alphabetical category

## Adding a Skill to README.md

Pick the appropriate category (see README categories) and add alphabetically:

```markdown
- [Skill Name](./skill-name/) - One-sentence description. Inspired by [Person/Source].
```

Rules: no emojis, consistent punctuation, one sentence, match existing format exactly.

## Skill Categories (README)

- Document Processing
- Development & Code Tools
- Data & Analysis
- Business & Marketing
- Communication & Writing
- Creative & Media
- Productivity & Organization
- Collaboration & Project Management
- Security & Systems
- App Automation via Composio

## Composio Skills

The `composio-skills/` directory contains 874 auto-generated skills for SaaS app automation via the Composio/Rube MCP. These are separate from the curated root-level skills and should not be manually edited.

## Conventions

- Folder names: lowercase, hyphens only (e.g., `my-new-skill/`)
- YAML descriptions with colons must be quoted: `description: "Skill: does something"`
- Write SKILL.md for another Claude instance to use — focus on non-obvious procedural knowledge
- Confirm before destructive operations; prefer safe, reversible actions
- Test skills on Claude.ai, Claude Code, and/or API before submitting

## Contributing

See `CONTRIBUTING.md` for the full pull request process. Branch naming: `add-<skill-name>`.
