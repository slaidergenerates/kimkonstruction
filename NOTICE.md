# Notices and attribution

Kim Konstruction is built on two open-source construction skill libraries. Their licences and what came from each
are below.

## claude-code-construction (MIT)

Most of this plugin's toolkit and skills come from **claude-code-construction** by dleerdefi
(https://github.com/dleerdefi/claude-code-construction), licensed under the MIT License. The full licence text,
with its copyright notice, is in [`LICENSE`](LICENSE).

Taken from it, and changed for this plugin (renamed namespace `kimkonstruction`, launchers moved from `bin/` to
`tools/`, the bid and subcontract skills left out, the hook's guard moved beside it, model invocation enabled for
the core workflows):

- `skills/`: construction-guide, project-setup, sheet-splitter, spec-splitter, schedule-extractor,
  tag-audit-and-takeoff, pe-review, code-researcher, submittal-log-generator, submittal-review, rfi-drafter
- `scripts/`, `reference/`, `tools/`, `hooks/`, `tests/` (except the tests named below), `dev/` checks,
  `docs/CM_SKILLS_SOP.md`, `docs/TROUBLESHOOTING.md`, `SECURITY.md` (rewritten)

Written for this plugin: `agents/kim.md`, the `plan-reader`, `spec-review` and `drawing-revision-check` skills,
`scripts/pdf/tile_page.py`, the RFI log and not-a-notice additions to `rfi_export.py`,
`tests/test_tile_page.py`, `tests/test_rfi_export.py`, `dev/make_sample_project.py` and the sample project.

## construction-agent-skills (CC BY 4.0)

Some content is adapted from **construction-agent-skills** by Constructelligence (https://constructelligence.co),
licensed under Creative Commons Attribution 4.0 International (CC BY 4.0,
https://creativecommons.org/licenses/by/4.0/). Each adapted file names its source and says what changed:

| File in this repository | Source | Changes |
| --- | --- | --- |
| `skills/rfi-drafter/references/follow-up-timeline.md` | `rfi-drafting/references/follow-up-timeline.md` | Tied to this plugin's RFI log; notice-letter link replaced |
| `skills/rfi-drafter/references/rfi-register.csv` | `rfi-drafting/templates/rfi-register.csv` | Unchanged |
| `skills/submittal-review/references/example-fire-door.md` | `submittal-review/examples/fire-door-product-data.md` | Attribution note added |
| `skills/drawing-revision-check/references/example-issue-12.md` | `drawing-revision-check/examples/architectural-issue-12.md` | Attribution note added |
| `skills/drawing-revision-check/SKILL.md` | `drawing-revision-check/SKILL.md` | Rewritten around this plugin's PDF readers, issue registry and drawing log |
| RFI rules in `skills/rfi-drafter/SKILL.md` and `references/quality-checks.md` (one question per RFI, about 250 words, a proposed interpretation to confirm, the register row, the notice reminder) | `rfi-drafting/SKILL.md` | Merged into the existing skill |
| The evidence and undeclared-substitution rules in `skills/submittal-review/references/review-writing.md` | `submittal-review/SKILL.md` | Merged into the existing review rules |

Constructelligence's notice applies to that content: it is provided as is, without warranty, and produces drafts,
not advice.

## No warranty

Everything Kim produces is a draft for a competent person to check. Nothing here replaces the project's design
professionals, a qualified engineer's calculation, the contract, or the authority having jurisdiction.
