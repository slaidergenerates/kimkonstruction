# Changelog

## 0.1.0 — 2026-12-09

First release of Kim Konstruction.

- **Kim agent** (`agents/kim.md`): a Project Engineer agent that routes requests to the four core workflows: read plans, review specs, compare submittals to drawings and specs, draft RFIs.
- **New skills:** `plan-reader`, `spec-review`, `drawing-revision-check`.
- **New tool:** `scripts/pdf/tile_page.py`, an overview plus overlapping vision-sized tiles of a sheet, so drawings are read at full resolution.
- **RFIs:** `rfi_export.py` adds a response-needed-by date, a not-a-notice disclaimer, and `--register` to add or update the RFI's row in a CSV RFI log; the skill enforces one question per RFI and adds the follow-up timeline.
- **Submittal review:** evidence and undeclared-substitution rules, and a worked example.
- Core workflows (sheet-splitter, submittal-review, rfi-drafter, schedule-extractor, project-setup) can be started by Kim; the long batch runs stay user-started.
- Sample project with planted problems (`examples/sample-project/`, `dev/make_sample_project.py`).
- Based on claude-code-construction 0.6.2 (MIT) and construction-agent-skills 2.0.0 (CC BY 4.0); see NOTICE.md.
