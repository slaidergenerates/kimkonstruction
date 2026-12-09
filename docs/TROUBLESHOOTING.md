# Troubleshooting

## Setup Issues

### "Python not found" / "Python 3.10+ not found"
Install Python 3.10+ from [python.org](https://www.python.org/downloads/). On Windows, check "Add Python to PATH" during installation (the `py` launcher also works). On macOS, Apple's built-in `python3` is 3.9, which is too old: install Python from python.org or with `brew install python`, then re-run `./setup`.

### Windows: "bash\r: No such file or directory" or "set: pipefail: invalid option name"
The scripts were checked out with Windows line endings. Current versions prevent this; if you see it, your clone predates the fix: delete it and clone again (or run `git rm -r --cached . && git reset --hard` inside it).

### "Skill not found" / Skills don't appear in autocomplete
The skills ship as the `kimkonstruction` plugin, so their commands are namespaced: type `/kimkonstruction:` to list them.

If none appear:
- Installed from the marketplace? Check `/plugin` (Installed tab), or run `claude plugin list`: you should see `kimkonstruction@kimkonstruction`.
- Using a clone? Start Claude Code with `claude --plugin-dir /path/to/kimkonstruction`, or run `dev/link` (macOS/Linux) to link it at `~/.claude/skills/kimkonstruction`.
- Start a new session or run `/reload-plugins` after changes.
- Organizations that restrict plugin marketplaces can block plugins; ask your admin.

### Kim doesn't start
Start a session as Kim with `claude --agent kimkonstruction:kim`. In a normal session, ask for construction work and Claude hands it to the Kim agent, or call a skill directly (`/kimkonstruction:plan-reader`).

### Setup hangs on Windows
The venv creation or pip install may take a minute on Windows. If it hangs longer than 5 minutes, try:
```bash
py -3 -m venv ~/.construction-skills/venv
~/.construction-skills/venv/Scripts/python -m pip install -r requirements.txt
cp requirements.txt ~/.construction-skills/venv/.requirements-installed
```

## Skill Issues

### "PDF too large for vision", or small text read wrong
Expected for construction drawings. Skills never read a PDF directly: they rasterize pages with PyMuPDF and read them as images. A whole sheet is too large to read at full resolution, so `plan-reader` reads a small overview for orientation and then vision-sized tiles (`scripts/pdf/tile_page.py`) or 300 DPI crops for values. If an answer looks wrong, ask Kim to re-read that area at 300 DPI and to show which tile or crop it read from.

### "No .construction/ directory"
That's fine: skills work without AgentCM, an optional separate tool whose projects are marked by `.construction/project.yaml`. Skills create `.construction/skills/` for their own working data on first use; your deliverables are always saved in the project folder. Run `/kimkonstruction:project-setup` to inventory your project files.

### "Blocked by the kimkonstruction plugin's project rules"
In a construction project, the plugin's hook refuses a tool call that breaks a rule the skills follow: running inline Python (`python -c`, a program fed on stdin), writing under `.construction/` outside `.construction/skills/`, or running a database client. The message tells Claude what to do instead, and Claude usually carries on that way. If you need Claude to do one of these yourself, outside a skill, set `CONSTRUCTION_SKILLS_NO_RULES_HOOK=1` where you start Claude Code (or in the `env` block of your Claude Code settings) and start a new session. The hook acts only in a folder with `.construction/` or a `CLAUDE.md` with a "Construction Project Context" section.

### Schedule extraction returns few or no rows
The skill uses two methods: pdfplumber table extraction first, then vision (it rasterizes the sheet and reads the schedule from the image) when pdfplumber finds no table or the result looks garbled. If both give poor results:
- Check the PDF has a text layer (not a scanned image); without one, pdfplumber finds nothing and the result depends on vision alone
- Try on a different sheet — some schedule layouts are harder to parse than others
- Ask for a specific sheet and schedule (for example "the door schedule on A-3.2") so the skill targets the right table
- Check the row and column counts the skill reports against the schedule on the sheet

### "pdfplumber not installed" or import errors
Skills run Python through `tools/construction-python`, which creates the venv at `~/.construction-skills/venv/` on first use and re-installs `requirements.txt` whenever it changes. To force a re-install, delete `~/.construction-skills/venv/.requirements-installed` and run `./setup` (or any skill) again. To do it by hand (on Windows use `Scripts/python` instead of `bin/python`):
```bash
~/.construction-skills/venv/bin/python -m pip install -r requirements.txt
```
Offline or locked-down machine? Set `CONSTRUCTION_SKILLS_NO_BOOTSTRAP=1` to stop the automatic install and use the Python already on your PATH.

### Submittal log has too many items, or items look wrong
The skill reads every spec section's extracted text and pulls submittal requirements from Part 1 (SUBMITTALS articles and others such as quality assurance and closeout), and from Parts 2 and 3 where a product or execution article requires one. It runs spec-splitter itself if spec text is missing, so you don't need to run it first. To judge the results:
- Check the **Confidence** column, and read the **Flag Reason** column on flagged items: these are the ones to check against the spec
- Open the **Extraction QA** sheet: it lists each spec section's extraction method, quality rating, items extracted and flagged items
- Sections rated DEGRADED or POOR in `.construction/skills/spec_text/manifest.json` have poor text extraction, and their items get a minimum confidence of MEDIUM. Check those sections against the source PDF

### Code research assumes the wrong jurisdiction
The skill is `/kimkonstruction:code-researcher`. It writes its project context, including the city, state and authority having jurisdiction (AHJ), to `.construction/skills/code-researcher/project_context.yaml`. `/kimkonstruction:project-setup` does not write a project context file; it appends project context to your `CLAUDE.md`. If the jurisdiction is wrong:
- Give the city, state and AHJ in your prompt
- Or correct the values in `project_context.yaml` and run the skill again

## File Organization

### "Where do I put my PDFs?"
Skills look for drawings and specs in your project directory. A typical structure:
```
my-project/
  drawings/           # or "01 - Drawings/"
    A-1.1.pdf
    A-3.2.pdf
  specs/              # or "02 - Specifications/"
    project_manual.pdf
```

The exact folder names don't matter — `/kimkonstruction:project-setup` will find and classify files anywhere in your project directory.

### "Do I need AgentCM?"
No. All skills work standalone: they rasterize PDF pages with the plugin's own scripts and read them as images, and never read PDFs directly. AgentCM is an optional structured data layer that makes skills faster and more accurate by pre-indexing drawings and specs.

## Getting Help

- File issues at the [GitHub repository](https://github.com/slaidergenerates/kimkonstruction/issues). Attach a crop of the area in question, never a client's full documents.
- Try the same question on `examples/sample-project/` to see whether the problem is the documents or the plugin.
