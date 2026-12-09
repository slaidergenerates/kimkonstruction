---
name: drawing-revision-check
description: >
  Check a new drawing issue (addendum, bulletin, ASI, reissued set,
  transmittal) against the drawing register or the previous issue: read
  each sheet's title block and revision block, find new, revised,
  unchanged, missing and unexpected sheets, revisions that go backwards or
  have no clouds or a vague description, and status that does not allow
  construction; produce the updated register, the sheets to withdraw from
  the field, and the queries. Triggers: 'new drawing issue', 'what changed
  in this revision', 'update the drawing log', 'are we on the latest
  drawings', 'check the addendum drawings'.
argument-hint: "<new drawing set or transmittal> [current drawing log]"
---

# Drawing Revision Check

A new drawing issue has arrived. Before it reaches the field, reconcile it against what the project has: every sheet new, revised, unchanged, missing or unexpected; every revision explained; nothing superseded left in use. Building from a superseded sheet is one of the most common and costly errors on a job, and "general update" is where unpriced changes hide.

Load the `construction-guide` skill before reading any project document.

## Allowed Scripts

Run every script through `"${CLAUDE_PLUGIN_ROOT}/tools/construction-python"`, with every path double-quoted:
- `${CLAUDE_PLUGIN_ROOT}/scripts/vision/analyze_title_block.py` — the title block region of a sheet
- `${CLAUDE_PLUGIN_ROOT}/scripts/pdf/tile_page.py` and `${CLAUDE_PLUGIN_ROOT}/scripts/pdf/rasterize_page.py` — the revision block, and the sheet to look for revision clouds
- `${CLAUDE_PLUGIN_ROOT}/scripts/pdf/pdf_text.py` and `${CLAUDE_PLUGIN_ROOT}/scripts/pdf/extract_text_region.py` — title block and revision block text, where there is a text layer
- `${CLAUDE_PLUGIN_ROOT}/scripts/pdf/find_pages.py` — index a bound issue and find each sheet number in it
- `${CLAUDE_PLUGIN_ROOT}/scripts/pdf/extract_annotations.py` — markups and clouds added as PDF annotations (Bluebeam)
- `${CLAUDE_PLUGIN_ROOT}/scripts/issue_manager.py` — log queries the design team must answer

Do not write scripts of your own, inline `python -c` included. Working files go under `.construction/skills/drawing-revision-check/{issue}/`.

## Inputs

Ask in one message for what is missing, and work with partial answers:
- **The issue:** the drawing PDFs, the transmittal, or a list of sheet numbers, titles, revisions and status.
- **The current register:** the project's drawing log (CSV, Excel, PDF) or the previous issue. Without AgentCM, the `plan-reader` register `.construction/skills/plan-reader/sheets.yaml` is the last set read, if it exists. In AgentCM mode, `.construction/INDEX.md` lists the sheets AgentCM holds; read, never write it.
- **Conventions:** revision codes (1, 2, 3; A, B; P1/C1), status codes (for construction, for permit, for bid, preliminary), and what the transmittal says the issue is.

## Workflow

1. **Read each sheet in the issue.** For a bound issue, index it first (`find_pages.py index`). For every sheet:
   - read the title block (`analyze_title_block.py`; if the title block is elsewhere, `tile_page.py` and read the tile that holds it): sheet number, title, revision, date, status or issue purpose;
   - read the revision block: every line, with its number, date and description. The revision in the title block must match the latest line of the revision block;
   - look for revision clouds and deltas on the sheet (`tile_page.py`; clouds are thin, so read tiles, not the overview) and for annotation markups (`extract_annotations.py`).
   Record what could not be read, with why, rather than guessing. Write the readings to `.construction/skills/drawing-revision-check/{issue}/sheets.json` with the Write tool.
2. **Compare with the register.** Classify every sheet:
   - **revised:** a new revision;
   - **unchanged:** in both at the same revision (re-issued with no change, or a change without a new revision?);
   - **missing:** in the register, not in the issue (withdrawn, or simply not reissued?);
   - **new:** in the issue, not in the register;
   - **backwards or skipped:** a revision lower than the register's, or a skipped revision;
   - **status down:** a sheet issued for construction before, now preliminary or for review.
3. **Check each sheet for internal consistency:** title block revision versus the revision block's last line; the date not earlier than the previous revision; the status allows construction where the work is about to be built.
4. **Check each revision is explained:** the description names what changed, and clouds or deltas show where. A new revision with no clouds and a vague description ("general update", "revised per comments") is a query. Where the description names a change, look at the clouded area and say in a line what it shows.
5. **Cost and schedule:** list the changes that could affect cost or schedule for the commercial team. Changes found in a revision may be changes in scope: the PM decides, not this skill.
6. **Produce:**
   - `Drawing Log - {issue}.csv` beside the drawings (a deliverable, never in `.construction/`), written with the Write tool, one row per sheet: `sheet,title,discipline,revision,revision_date,status,issue,result,superseded_revision,notes`. Keep the columns of the project's own log when it has one;
   - the sheets to **withdraw** from the field (the superseded revisions), and the ones **not** to withdraw yet (a status that went down leaves the earlier sheet in force until resolved);
   - the **queries** to the design team, numbered, each naming the sheet and what is unclear. Log each with `issue_manager.py add --source-skill "drawing-revision-check" --severity warning` (or `conflict` when two documents disagree), so the `rfi-drafter` skill can turn it into an RFI when the user asks;
   - a short summary in chat: counts by result, the withdrawals, the queries, and what could not be read.

`references/example-issue-12.md` shows the shape of a good answer.

## Rules

- A title block you could not read is reported as unread, never filled in from the transmittal.
- The transmittal is a claim about the issue; the sheets are the evidence. Where they disagree, report both.
- Never tell the user to discard a sheet whose replacement is not for construction.
- Draft only: the person responsible for document control checks the result against the drawings.
