---
name: spec-review
description: >
  Review a specification section the way a Project Engineer does before
  buyout: extract what it requires (products, performance, standards,
  submittals, QA, warranty), check it against itself, Division 01, the other
  sections it names and the drawings, and report conflicts, gaps and
  leftover boilerplate with both sources cited, logging design-team
  questions as issues. Triggers: 'review the spec', 'review section 08 71
  00', 'check the specs against the drawings', 'what does this spec
  require', 'spec conflicts'. Not for a submittal package
  (submittal-review) or a full submittal register (submittal-log-generator).
argument-hint: "<section number or spec PDF> [focus, e.g. 'against the door schedule']"
---

# Spec Review

Read a specification section completely, pull out what it actually requires, and find what will cause trouble later: requirements that contradict the drawings or each other, references to sections that are not in the project manual, editor's notes and unselected options left in, scope that no section covers. Every finding cites both sources and says who must act.

Load the `construction-guide` skill before reading any project document. Never state a spec requirement you have not read in the section's text, and never state a code requirement you have not retrieved.

## Allowed Scripts

Run every script through `"${CLAUDE_PLUGIN_ROOT}/tools/construction-python"`, with every path double-quoted:
- `${CLAUDE_PLUGIN_ROOT}/scripts/pdf/pdf_text.py` — text of a single section PDF, or of manual pages not yet split (`--pages`, `--output`)
- `${CLAUDE_PLUGIN_ROOT}/scripts/pdf/find_pages.py` — find the drawing pages that mention the section's products, types or keynotes
- `${CLAUDE_PLUGIN_ROOT}/scripts/pdf/tile_page.py`, `${CLAUDE_PLUGIN_ROOT}/scripts/pdf/rasterize_page.py`, `${CLAUDE_PLUGIN_ROOT}/scripts/pdf/crop_region.py`, `${CLAUDE_PLUGIN_ROOT}/scripts/pdf/extract_text_region.py` — read drawing sheets, and spec pages with no text layer
- `${CLAUDE_PLUGIN_ROOT}/scripts/issue_manager.py` — log design-team questions for `rfi-drafter`
- `${CLAUDE_PLUGIN_ROOT}/scripts/corrections_append.py` — AgentCM mode: record a correction of AgentCM's data (`${CLAUDE_PLUGIN_ROOT}/reference/agentcm-mode.md`)

Do not write scripts of your own, inline `python -c` included. Working files go under `.construction/skills/spec-review/{section}/` (the section number with spaces as hyphens, `08-71-00`), written with the Write tool.

## Workflow

```
- [ ] 1. Get the section text
- [ ] 2. Read it whole and extract the requirements
- [ ] 3. Check the section against itself
- [ ] 4. Check it against Division 01 and the sections it names
- [ ] 5. Check it against the drawings
- [ ] 6. Coordination and scope gaps
- [ ] 7. Report and log
```

### 1. Get the section text

1. **Mode.** Read `.construction/project.yaml`: present and readable means AgentCM mode, where the section's text is `.construction/specs/<section>.txt` (`08 71 00` is `08-71-00.txt`) as listed in `.construction/INDEX.md`. Follow `${CLAUDE_PLUGIN_ROOT}/reference/agentcm-mode.md`.
2. **Without AgentCM**, use `.construction/skills/spec_text/` (`08 71 00` is `08_71_00.txt`) and check its quality in `manifest.json`. If the manual is bound and there is no extracted text, invoke the `kimkonstruction:spec-splitter` skill (Skill tool) first. For a single section PDF the user hands you, `pdf_text.py "{section.pdf}" --output ".construction/skills/spec-review/{section}/text.txt"`.
3. A section rated DEGRADED or POOR, or a page `pdf_text.py` marks VISION, is read from the page image (`rasterize_page.py` at 200 DPI). Say which pages were read that way.
4. Note the section's date or issue and check the project's addenda for changes to it. An addendum that changes the section governs; read it with the section.

### 2. Read it whole and extract the requirements

Read every part: Part 1 General, Part 2 Products, Part 3 Execution, and any schedules or attachments at the end. Do not skim to the parts the question mentions; conflicts hide between parts.

Write `.construction/skills/spec-review/{section}/requirements.json` with the Write tool: one entry per requirement, each with its article reference, so every later finding can cite it.

```json
[
  {"ref": "2.02.A", "type": "product", "text": "Exit devices: rim type, UL 305 listed", "values": {"listing": "UL 305"}},
  {"ref": "1.04.B", "type": "submittal", "text": "Hardware schedule organized by hardware set", "submittal": "Shop Drawings"}
]
```

Types: `product`, `performance`, `standard`, `submittal`, `qa` (qualifications, mock-ups, testing, inspections), `execution`, `warranty`, `closeout`, `scope` (related work, by others, allowances, alternates), `substitution`. Pick up submittals and tests stated outside Part 1 too ("submit a sample panel" in Part 3).

### 3. Check the section against itself

Look for, and record each as a finding with both article references:
- Part 2 and Part 3 that disagree (a product in Part 2 that Part 3 installs differently, or a Part 3 step for a product Part 2 never specifies);
- a submittal the section needs to verify a requirement but does not ask for (a performance value with no test report or data required), and submittals listed for products the section does not include;
- the same property given two values (thickness, gauge, rating, finish, warranty term);
- leftover editing: bracketed options (`[ ]`), "Retain", "Delete", editor's or specifier's notes, another project's name, a manufacturer list with "or equal" in one article and "no substitutions" in another;
- reference standards cited without an edition where the section relies on a specific edition. Write that as a question for the design team to confirm the edition; do not claim a standard is withdrawn or superseded unless you have retrieved that fact.

### 4. Check it against Division 01 and the sections it names

1. Read the Division 01 sections that govern what this section relies on when they are in the manual: submittal procedures (01 33 00), substitution procedures (01 25 00), quality requirements (01 40 00), closeout (01 77 00, 01 78 00). A requirement here that departs from Division 01 is a finding unless the section says it modifies Division 01.
2. For every section this one names ("Section 07 92 00 Joint Sealants", "Related Requirements"), confirm the section is in the project manual (spec-splitter's `spec_index.yaml`, the manual's table of contents, or INDEX.md). A reference to a section that is not in the manual is a finding: the work may have no specification.
3. Where this section and a related section both claim, or both disclaim, the same work (furnish versus install, who provides blocking, who connects), record it as a scope finding.

### 5. Check it against the drawings

Drawings say where and how much; specifications say what and how well. Check that they describe the same work:
1. Find where the section's work appears: keynotes that cite the section, schedules with its product types (door, hardware, finish, fixture, equipment), legends and general notes. `find_pages.py find` on the drawing set's index with the product type codes, the section number and the key product names finds the sheets; read them as the `plan-reader` skill does (tiles, 300 DPI crops of the values, title block for revision).
2. Compare field by field and record each mismatch with both sources:
   - type designations on the drawings that the section does not define (a scheduled `ACT-3` when the section has `ACT-1` and `ACT-2`), and types the section defines that no drawing uses;
   - sizes, ratings, finishes, colors, gauges and performance values that differ;
   - work the drawings show that no section covers, and work the section includes that no drawing locates;
   - "by others", "NIC", "owner furnished" notes on the drawings that the section does not explain, or that name no party.
3. Never conclude the drawings omit something until you have looked at the sheet image, not only searched its text.

### 6. Coordination and scope gaps

Apply `${CLAUDE_PLUGIN_ROOT}/skills/pe-review/references/coordination-matrix.md` to the interfaces this section's work has with other trades, `${CLAUDE_PLUGIN_ROOT}/skills/pe-review/references/scope-gaps.md` at each trade boundary, and `${CLAUDE_PLUGIN_ROOT}/skills/pe-review/references/absence-checklists.md` for what this division usually needs and this section lacks. Questions about which codes or authorities apply go to the `code-researcher` skill when the user agrees; otherwise list them as open questions, each naming the authority. Never answer one from memory.

### 7. Report and log

Write the report with the Write tool as `Spec Review - {section} {title}.md` in the project's specs folder, or the project root (a deliverable, never in `.construction/`):

```
# Spec Review — {section} {title}
Project / manual / section date / addenda checked / reviewed {date} (draft for PE review)

## Summary
{2–4 lines: what the section covers, the findings that matter most, what could not be checked}

## Key requirements
| Ref | Type | Requirement |            (products, performance, standards, QA, warranty)

## Submittals this section requires
| Ref | Submittal | Type | Action or information |

## Findings
| # | Severity | Finding | Section says | Other document says | Action | Owner |

## Questions for the design team        (each logged as an issue: ISS-...)
## Code and authority questions          (open, or researched with a code-researcher source)
## Not checked                          (pages unreadable, drawings not available, sections missing)
```

Severity: `critical` (life safety, structural, fire rating), `high` (will cause wrong material to be bought or rework), `medium`, `low` (clarity). Owner: `design_team`, `gc`, `subcontractor`, `owner`.

Log every design-team finding with `issue_manager.py add --source-skill "spec-review"` (command and severity mapping in construction-guide's Issue Registry paragraph), with `--spec-sections`, `--sheets` and an `--rfi-subject`, and put the issue id in the report. Never draft the RFI here; tell the user the `rfi-drafter` skill turns logged issues into RFIs when they ask.

Then tell the user, briefly: the findings that matter most (each with both sources and the action), the issues logged, what was not checked, and where the report is.

## Rules

- Every requirement you state carries its article reference from text you read.
- Surface conflicts; never resolve them. The more stringent requirement governing within a section is a precedence rule for the PE to apply, not a reason to drop the finding.
- "Or equal" and "or approved equal" are different; never conflate them.
- A reference to a code, standard or authority requirement you did not retrieve is a question, not a finding.
- Draft only: the PE decides what is sent.
