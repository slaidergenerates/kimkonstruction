---
name: plan-reader
description: >
  Read construction drawings accurately: orient on a drawing set, find and
  read the sheets that answer a question, follow callouts, schedules and
  keynotes, and answer with sheet and detail citations and a confidence
  grade; summarize sheets or a whole set on request; log conflicts found
  while reading. Triggers: 'read the plans', 'what does sheet A-201 show',
  'find X on the drawings', 'ceiling height in room 104', 'summarize the
  drawings', 'what's on this sheet'. Not for reviewing a submittal
  (submittal-review) or a spec section (spec-review).
argument-hint: "<question about the drawings, or a sheet number> [drawing set PDF]"
---

# Plan Reader

Read drawings the way a careful Project Engineer does: orient first, find the right sheet, read the value at full resolution, check it against the other documents that govern it, and say where every number came from. A plan reader that is fast and wrong is worse than none, so every rule below favors accuracy.

Load the `construction-guide` skill before reading any project document. Its rules apply here: never read a PDF directly, figured dimensions only, cite every claim, grade every answer.

## Allowed Scripts

Run every script through `"${CLAUDE_PLUGIN_ROOT}/tools/construction-python"`, with every path double-quoted:
- `${CLAUDE_PLUGIN_ROOT}/scripts/pdf/pdf_text.py` — a page's text layer, and whether it has one (`--summary` for the verdicts)
- `${CLAUDE_PLUGIN_ROOT}/scripts/pdf/find_pages.py` — index a bound set once; find the pages that mention a sheet number, tag or room
- `${CLAUDE_PLUGIN_ROOT}/scripts/pdf/tile_page.py` — overview plus vision-sized tiles of a sheet
- `${CLAUDE_PLUGIN_ROOT}/scripts/pdf/rasterize_page.py` — one region of a sheet at high DPI (`--crop`, percentages)
- `${CLAUDE_PLUGIN_ROOT}/scripts/pdf/crop_region.py` — crop an image you already rasterized
- `${CLAUDE_PLUGIN_ROOT}/scripts/pdf/extract_text_region.py` — tables, and where a word sits on the page (`--words --match`)
- `${CLAUDE_PLUGIN_ROOT}/scripts/vision/analyze_title_block.py` — the title block region of a sheet
- `${CLAUDE_PLUGIN_ROOT}/scripts/pdf/annotate_pdf.py` — mark a finding on a copy of a sheet, when the user asks for a markup
- `${CLAUDE_PLUGIN_ROOT}/scripts/issue_manager.py` — log a conflict or gap for `rfi-drafter`
- `${CLAUDE_PLUGIN_ROOT}/scripts/corrections_append.py` — AgentCM mode: record a correction of AgentCM's data (`${CLAUDE_PLUGIN_ROOT}/reference/agentcm-mode.md`)

Do not write scripts of your own, inline `python -c` included. Page images, tiles and notes are working data: keep them under `.construction/skills/plan-reader/` in the project, never in `/tmp`.

## Workflow

```
- [ ] 1. Mode and orientation
- [ ] 2. Locate the sheets
- [ ] 3. Read at full resolution
- [ ] 4. Cross-reference
- [ ] 5. Answer
- [ ] 6. Log what the design team must answer
```

### 1. Mode and orientation

1. Read `.construction/project.yaml`. Present and readable means AgentCM mode: find sheets through `.construction/INDEX.md`, read their text from `.construction/sheets/`, and look at drawings only through `crop.sh` as `${CLAUDE_PLUGIN_ROOT}/reference/agentcm-mode.md` describes. Skip to Step 2.
2. Otherwise find the drawing sets (folders such as `drawings/`, `plans/`, `01 - Drawings/`; skip `.claude/` and `.construction/`). A `sheet_index.yaml` beside split sheets maps sheet numbers to files.
3. If `.construction/skills/plan-reader/sheets.yaml` exists, read it: it is this project's sheet register from earlier reads (below). Check its `source` files are unchanged (`ls -l`); a newer PDF means a new issue, so re-read the title blocks of what changed.
4. If there is no register, build it once per set:
   - **Split sets** (`sheet_index.yaml`): take sheet numbers and titles from the index.
   - **Bound sets:** index the text layer with `find_pages.py index --pdf "{set}" --output ".construction/skills/plan-reader/pages_{n}.json"`. For more than a quick lookup in a large bound set (over about 20 sheets), invoke the `kimkonstruction:sheet-splitter` skill first; it renames sheets from their title blocks.
   - Read the cover sheet or drawing index (the sheet list), the general notes, and the abbreviation and symbol legends. Rasterize them as in Step 3; these govern how every other sheet is read.
   - Write `.construction/skills/plan-reader/sheets.yaml` with the Write tool:
     ```yaml
     source: ["drawings/Architectural Set.pdf"]   # files read, for change checks
     project: {name: ..., number: ..., architect: ..., phase: ..., date: ...}
     sheets:
       - {sheet: A-101, title: FIRST FLOOR PLAN, file: drawings/Architectural Set.pdf, page: 7, rev: "2", rev_date: 2026-03-04, scales: ['1/8" = 1''-0"'], status: issued for construction}
     not_read: []   # pages whose title block could not be read, with why
     ```
     Fill `rev`, `rev_date` and `scales` only from a title block you looked at. Leave a field out rather than guess.

### 2. Locate the sheets

Decide which sheets can answer the question before opening any:
- by title from the register (floor plans for location and extent; schedules for types, sizes and finishes; details and sections for assemblies; general notes for what applies everywhere);
- by text: `find_pages.py find --index "{pages json}" --terms "104" "CORRIDOR" "D-104"`, or `extract_text_region.py "{pdf}" {page} --words --match "^104$"` for where on the sheet a tag sits;
- by reference: a callout bubble on one sheet names the detail and sheet that governs.

A search that finds nothing does not prove absence: the sheet may have no text layer (`pdf_text.py --summary` says VISION). Look before concluding anything is missing.

### 3. Read at full resolution

Vision shrinks a large image before reading it, so a whole sheet at 200 DPI loses every dimension and note. Read sheets this way:

1. **Overview and tiles** for any sheet you need to read beyond its title block:
   ```bash
   "${CLAUDE_PLUGIN_ROOT}/tools/construction-python" "${CLAUDE_PLUGIN_ROOT}/scripts/pdf/tile_page.py" "{pdf}" {page} --output-dir ".construction/skills/plan-reader/tiles/{sheet}"
   ```
   Look at `overview.png` to orient (title block, north arrow, grids, where each view sits). Then read the tiles that cover the area in question; `tiles.json` gives each tile's box as fractions of the page. Never read a dimension, note or tag from the overview.
2. **Fine print** (dimension strings, small notes, schedule cells) at 300 DPI on just that region:
   ```bash
   "${CLAUDE_PLUGIN_ROOT}/tools/construction-python" "${CLAUDE_PLUGIN_ROOT}/scripts/pdf/rasterize_page.py" "{pdf}" {page} --dpi 300 --crop {x1},{y1},{x2},{y2} --output ".construction/skills/plan-reader/pages/{sheet}_{what}.png"
   ```
   `--crop` takes percentages of the page (the tile box fractions times 100). Keep a crop small enough to stay under about 1500 px on its long edge at that DPI, or tile the region with `tile_page.py --region`.
3. **Title block** of every sheet you cite: `analyze_title_block.py "{pdf}" --page {page} --output ".construction/skills/plan-reader/pages/{sheet}_tb.png"`. Confirm sheet number, revision and date, and the scale of the view you read. If the title block is not in the bottom-right corner, tile the sheet instead.
4. **Text layer as a pointer, image as the answer.** `extract_text_region.py` and `pdf_text.py` tell you where to look and what to expect; the value you report is the one the image shows. When they disagree, the image wins, and say so.
5. **Schedules:** read the column headers and the row together in one crop; never carry a value across rows by counting lines. Confirm the row's mark before reading the value.
6. If text is still unreadable at 300 DPI, say it is illegible and where. Never fill it in from what it probably says.

### 4. Cross-reference

Before answering, check the other documents that govern the same thing (construction-guide, Document Authority & Precedence):
- follow each callout, section cut and "see sheet" note on the area to its target, and read the target;
- read the keynote legend for each keynote number and the general notes that apply to the area;
- for a material, product or performance question, read the specification section (spec text from `.construction/skills/spec_text/`, or `.construction/specs/` in AgentCM mode): drawings say where and how much, specifications what and how well;
- check the revision block and any addenda, ASIs or responded RFIs in the project for changes to the area;
- run the red-flag scan in `${CLAUDE_PLUGIN_ROOT}/skills/pe-review/references/red-flags.md` on what you looked at, even if unrelated to the question.

### 5. Answer

Follow construction-guide's Output Standards:
- **Direct answer** first, with its citation (`[A-101, Room 104, grid C-4]`, `[5/A-501]`, `[Door Schedule A-601, Door 104]`).
- **Confidence:** CONFIRMED only when two documents agree; PROBABLE from one source; CONFLICTING with both values, both sources and which governs by precedence; NOT FOUND with where you looked; OPEN when only the field can answer.
- **Cross-reference findings**, **conflicts and gaps**, then **recommended actions**.
- Dimensions are the figured dimensions on the drawing, never scaled. If a dimension is not given, say so; do not compute one from the scale unless the user asks for an estimate, and then label it an estimate.

**Summaries** ("summarize sheet A-101", "what's in this drawing set"): per sheet, give the title, scale(s), revision, what the views show, schedules and keynotes on it, the sheets it references, and anything notable (NIC or by-others notes, clouded revisions, holds). For a set of more than about 15 sheets, fan out by discipline with the Agent tool, five to ten sheets per worker, each worker following Steps 3–4 for its sheets and writing `.construction/skills/plan-reader/notes/{sheet}.md` with the Write tool; then assemble from those files, never from the workers' replies. When the user wants the summary as a file, write `Drawing Summary - {set or sheet}.md` in the project root (a deliverable, never in `.construction/`).

**Markups**, only when asked: write the items JSON for `annotate_pdf.py` (it takes `--pdf`, `--items`, `--output`, `--author`) and save the marked-up copy beside the drawings as `{sheet} - Kim markup.pdf`, never over the original.

### 6. Log what the design team must answer

Each conflict between documents, missing information, or question only the architect or engineer can answer goes to the issue registry, with the citations you gathered:

```bash
"${CLAUDE_PLUGIN_ROOT}/tools/construction-python" "${CLAUDE_PLUGIN_ROOT}/scripts/issue_manager.py" add \
  --source-skill "plan-reader" --severity {info|warning|conflict|safety} --confidence {high|medium|low} \
  --description "{what each document shows, with values}" \
  --sheets "{A-101,A-501}" --spec-sections "{if any}" --elements "{tags, rooms, doors}" \
  --context "{the question that surfaced it}" --rfi-subject "{one-line subject}"
```

Tell the user what you logged and that the `rfi-drafter` skill turns it into an RFI when they ask. Never draft the RFI from here.

## Rules

- Never fabricate a dimension, tag, note, revision or sheet number. Unreadable is an answer.
- Confirm the scale and the revision of every view you report from.
- One sheet's text layer and its image are one source: a value read both ways is PROBABLE, not CONFIRMED.
- Larger-scale details govern smaller-scale plans; specific notes govern general notes; schedules govern type and finish; plans govern location and extent; later revisions govern earlier ones.
- Surface conflicts; never resolve them silently by picking one.
