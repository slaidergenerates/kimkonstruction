# Sample project: Sample Clinic Renovation

Invented documents for trying Kim. The project, firms and products are fictitious.

- `drawings/Sample Clinic - Architectural.pdf`: G-001 cover and drawing index, A-101 first floor plan, A-601 door schedule
- `specs/08 71 00 - DOOR HARDWARE.pdf`: one specification section
- `submittals/08 71 00-001 R0 - Door Hardware.pdf`: a door hardware submittal

Problems are planted for Kim to find. The list is in the docstring of `dev/make_sample_project.py`; try Kim first, then compare.

Things to ask, with the plugin loaded and Claude Code opened in this folder:

- "What's the clear width of corridor 102? Is it consistent?"
- "Review spec section 08 71 00 against the drawings."
- "Review the door hardware submittal."
- "Write an RFI for the door 104 hardware set."

Regenerate the PDFs with `tools/construction-python dev/make_sample_project.py` from the repository root.
