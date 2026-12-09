# Kim Konstruction

**Kim** is a construction Project Engineer agent for [Claude Code](https://code.claude.com). Point Kim at a project folder and ask in plain language. Kim:

- **reads plans:** finds the right sheet, reads values at full resolution, follows callouts, schedules and keynotes, and answers with the sheet and detail it came from;
- **reviews specs:** pulls out what a section actually requires and checks it against itself, Division 01, the sections it names, and the drawings;
- **compares submittals to the drawings and specs:** traces every requirement from the contract documents *before* opening the submittal, then reviews it element by element, catching undeclared substitutions and missing items, with a completeness gate;
- **creates RFIs:** one clear question with references, a proposed answer to confirm, and a needed-by date, exported to Word with a row in your RFI log.

Kim is built for accuracy, not speed. Every value comes from a page Kim looked at, every claim cites its source (`[A-101, Room 104]`, `[5/A-501]`, `[08 71 00, 2.04.A]`), and every answer is graded CONFIRMED, PROBABLE, CONFLICTING, NOT FOUND or OPEN. Kim surfaces conflicts and never resolves them silently. Kim drafts; a person reviews and sends.

## Install

You need Claude Code, Python 3.10+, and Git Bash on Windows. The skills' Python environment is created automatically the first time a script runs (about a minute), or up front with `./setup`.

**From the marketplace**, inside Claude Code:

```
/plugin marketplace add slaidergenerates/kimkonstruction
/plugin install kimkonstruction@kimkonstruction
```

**From a clone**, for the newest changes:

```bash
git clone https://github.com/slaidergenerates/kimkonstruction
```

```bash
cd kimkonstruction && ./setup
```

Then start Claude Code in your project folder with the plugin loaded:

```bash
claude --plugin-dir /path/to/kimkonstruction
```

## Use

**Talk to Kim directly.** Start the session as Kim:

```bash
claude --agent kimkonstruction:kim
```

Or stay in a normal session and ask; Claude hands construction work to the Kim agent and its skills. Or call a skill by name:

| Ask | Or type |
|---|---|
| "What's the clear width of corridor 102?" "Summarize the architectural set." | `/kimkonstruction:plan-reader` |
| "Review section 08 71 00 against the drawings." | `/kimkonstruction:spec-review` |
| "Review the door hardware submittal." | `/kimkonstruction:submittal-review` |
| "Write an RFI for the door 104 hardware set." "Turn the open issues into RFIs." | `/kimkonstruction:rfi-drafter` |
| "Addendum 2 drawings came in: what changed?" | `/kimkonstruction:drawing-revision-check` |

First time in a project, run `/kimkonstruction:project-setup` (after `/init` if you have no `CLAUDE.md`). It inventories the folder and records the project's context.

### How the pieces fit

```
drawings ─┐                                   ┌─> answers with citations
specs ────┼─> plan-reader / spec-review ──────┤
          │   submittal-review ───────────────┼─> review workbook + marked-up PDF
          │   drawing-revision-check ─────────┤
          │                                   └─> issue registry (.construction/skills/issues/)
          │                                                │  you choose which issues
          └────────────────────────────────────────────────┴─> rfi-drafter ─> RFI .docx + RFI Log.csv
```

Every skill that finds a conflict or gap logs it as an **issue**; none writes an RFI on its own. When you ask, `rfi-drafter` turns the issues you pick into RFIs.

### Try it on the sample project

`examples/sample-project/` is a small invented clinic project: a three-sheet architectural set, the door hardware spec section, and a hardware submittal, with problems planted for Kim to find (`dev/make_sample_project.py` lists them). Open Claude Code there with the plugin loaded and ask Kim to review the submittal.

## Skills

| Skill | What it does | Started by |
|---|---|---|
| `plan-reader` | Read drawings: orient, locate sheets, read at full resolution (tiles and 300 DPI crops), cross-reference, cite and grade | Kim or you |
| `spec-review` | Review a spec section against itself, Division 01, related sections and the drawings | Kim or you |
| `submittal-review` | Full PE review of a submittal: requirement trace, inventory, per-element review, package questions, trade routing, completeness gate, Excel review and PDF markup | Kim or you |
| `rfi-drafter` | Draft RFIs (firm template or generic .docx, plus RFI log row) and manage the issue registry. Only on request | Kim or you |
| `drawing-revision-check` | Reconcile a new drawing issue against the drawing log | Kim or you |
| `sheet-splitter`, `spec-splitter` | Split bound drawing sets and project manuals; extract spec text | Kim or you |
| `schedule-extractor` | Door, window, finish, panel schedules to Excel | Kim or you |
| `pe-review` | Coordination, scope gaps, "what's missing" | Kim or you |
| `code-researcher` | Which codes and authorities apply, researched with sources | Kim or you |
| `project-setup` | Inventory a project folder and record its context | Kim or you |
| `construction-guide` | The operating rules every skill loads: data access, precedence, output standards | Automatic |
| `submittal-log-generator` | A submittal register from every spec section (long batch run) | You |
| `tag-audit-and-takeoff` | Count-based takeoff and tag audit across sheets (long batch run) | You |

Deliverables go in your project folder where you can see them. Working data goes in the hidden `.construction/skills/` folder.

## What's next

Bids and subcontracts, schedule narratives, and more of the field workflows are planned. The upstream library's bid-tabulator, bid-evaluator and subcontract-writer can be brought in when needed.

## For contributors

The contributor guide is [`.claude/CLAUDE.md`](.claude/CLAUDE.md). Run `bash dev/gate` before every commit: it validates the plugin, runs the unit tests, and checks that every path a skill names resolves.

## Credits and licence

MIT; see [`LICENSE`](LICENSE). Built on [claude-code-construction](https://github.com/dleerdefi/claude-code-construction) by dleerdefi (MIT), with content adapted from *construction-agent-skills* by [Constructelligence](https://constructelligence.co) (CC BY 4.0). [`NOTICE.md`](NOTICE.md) lists what came from where.

Kim produces drafts. A named, competent person checks everything before it leaves your company.
