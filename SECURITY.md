# Security policy

## Reporting a vulnerability

Please do not report a vulnerability in a public issue or pull request. Use GitHub's private reporting: on the
repository page, open the **Security** tab and choose **Report a vulnerability**.

Include the plugin's version (`version` in `.claude-plugin/plugin.json`), your operating system, the skill you
ran, and the steps that show the problem. For a problem with a document, attach a small PDF made for the purpose,
never a client's drawings or specifications.

## What the plugin does on your machine

The plugin is a set of Claude Code skills, one agent, and the Python scripts they run. It has no server and no
service of its own.

- **Files it reads:** the project documents in the folder Claude Code is opened in. With AgentCM, also AgentCM's
  files under `.construction/`, never its database.
- **Files it writes:** deliverables (reports, spreadsheets, Word documents, marked-up PDF copies, split PDFs, the
  RFI log) in the project folder, and working data in `.construction/skills/`. Outside the project, only its Python
  environment at `~/.construction-skills/venv` and a config file beside it (`tools/construction-python` and
  `./setup`).
- **Scripts:** skills run only the scripts in this repository and never write their own.
- **Hook:** in a construction project (a folder with `.construction/`, or a `CLAUDE.md` with project-setup's
  "Construction Project Context" section), a PreToolUse hook (`hooks/hooks.json`,
  `scripts/hooks/project_rules.py`) refuses inline Python, writes under `.construction/` outside
  `.construction/skills/`, and database clients. It reads the tool call and those two markers and sends nothing.
  Elsewhere it does nothing. Set `CONSTRUCTION_SKILLS_NO_RULES_HOOK=1` to turn it off. It is a guardrail, not a
  sandbox.
- **Network:** the first time a script runs, `pip` installs `requirements.txt` from PyPI into the environment.
  `code-researcher` uses Claude Code's web search to confirm code editions and wording. With AgentCM, two skills use
  its local API on 127.0.0.1. Nothing else goes out from the plugin; what Claude Code sends is governed by your
  Claude Code settings.

## Keeping your documents private

Drawings, specifications and submittals are often confidential. Never attach a client's documents to an issue or
pull request without permission. A crop of the area in question is enough.
