#!/usr/bin/env python3
"""
rfi_export.py — Generate an RFI Word document (.docx).

Two modes:
  1. Template mode: populate the user's RFI template with field data
  2. Generic mode: build a standard RFI document from scratch (fallback)

Template mode (preferred):
  python rfi_export.py \
    --template firm_rfi_form.docx \
    --mapping rfi_template_map.json \
    --data rfi_draft.json \
    --output RFI-026.docx

Generic mode (no template):
  python rfi_export.py \
    --data rfi_draft.json \
    --output RFI-026.docx

Input JSON format (--data):
{
  "project_name": "...",
  "project_number": "...",
  "rfi_number": "RFI-026",
  "date": "2026-04-05",
  "from": { "name": "...", "company": "..." },
  "to": { "name": "...", "company": "..." },
  "subject": "...",
  "spec_section": "...",
  "drawing_ref": "...",
  "description": "...",
  "suggested_resolution": "...",
  "impact": "...",
  "attachments": ["..."],
  "date_needed": "2026-04-12",          (optional: response needed by)
  "discipline": "Architecture",          (optional, register column)
  "cost_impact": "TBC",                  (optional, register column)
  "time_impact": "TBC",                  (optional, register column)
  "notice_required": "Check contract",   (optional, register column)
  "issue_ids": ["ISS-2026-0001"],        (optional, register column)
  "notice_disclaimer": true              (optional; false drops the footer)
}

Register (optional): --register "RFI Log.csv" adds or updates this RFI's row in
the project's RFI log, a CSV with the columns in REGISTER_COLUMNS. A row whose
rfi_no matches is replaced, so re-exporting an edited RFI never duplicates it.

Mapping JSON format (--mapping):
{
  "template_path": "firm_rfi_form.docx",
  "template_hash": "sha256...",
  "field_mappings": [
    {"field": "project_name", "type": "table_cell", "table_index": 0, "row": 0, "col": 1},
    {"field": "description", "type": "placeholder", "search_text": "[DESCRIPTION]"},
    {"field": "subject", "type": "content_control", "tag": "Subject"}
  ]
}

Requires: python-docx (pip install python-docx)

This is a THIN FORMATTER. It renders pre-populated content into the
document. All content decisions are made upstream by Claude Code.
"""

import argparse
import csv
import hashlib
import json
import sys
from datetime import date
from pathlib import Path

from shared import safe_output_path

try:
    from docx import Document
    from docx.shared import Pt
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    HAS_DOCX = True
except ImportError:
    HAS_DOCX = False


NOT_A_NOTICE = ("This RFI requests information. It is not a notice of a claim for time or money "
                "under the contract; any such notice will be issued separately.")

REGISTER_COLUMNS = ["rfi_no", "date_sent", "subject", "to_party", "discipline", "references",
                    "date_needed", "status", "date_answered", "answer_summary", "cost_impact",
                    "time_impact", "notice_required", "linked_records"]


def register_row(rfi_data: dict) -> dict:
    """The RFI log row for a drafted (not yet sent) RFI."""
    refs = [r for r in (rfi_data.get("drawing_ref", ""), rfi_data.get("spec_section", "")) if r and r != "N/A"]
    to = rfi_data.get("to", {}) or {}
    return {
        "rfi_no": rfi_data.get("rfi_number", "TBD"),
        "date_sent": "",
        "subject": rfi_data.get("subject", ""),
        "to_party": to.get("company", "") if isinstance(to, dict) else str(to),
        "discipline": rfi_data.get("discipline", ""),
        "references": "; ".join(refs),
        "date_needed": rfi_data.get("date_needed", ""),
        "status": "Draft",
        "date_answered": "",
        "answer_summary": "",
        "cost_impact": rfi_data.get("cost_impact", "TBC"),
        "time_impact": rfi_data.get("time_impact", "TBC"),
        "notice_required": rfi_data.get("notice_required", "Check contract"),
        "linked_records": "; ".join(rfi_data.get("issue_ids", []) or []),
    }


def update_register(register_path: str, rfi_data: dict) -> str:
    """Add this RFI's row to the CSV log, or replace the row with the same rfi_no. Returns 'added' or 'updated'.
    Columns the log has beyond REGISTER_COLUMNS are kept; a replaced row keeps its own values for them."""
    path = Path(register_path)
    row = register_row(rfi_data)
    rows, columns = [], list(REGISTER_COLUMNS)
    if path.exists() and path.stat().st_size:
        with open(path, newline="", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            columns = list(reader.fieldnames or REGISTER_COLUMNS)
            rows = list(reader)
        columns += [c for c in REGISTER_COLUMNS if c not in columns]
    outcome = "added"
    for i, existing in enumerate(rows):
        if existing.get("rfi_no") == row["rfi_no"] and row["rfi_no"] not in ("", "TBD"):
            # Keep what the team filled in after the draft (sent date, answer, status beyond Draft).
            merged = dict(existing)
            for key, value in row.items():
                if key in ("date_sent", "date_answered", "answer_summary") and existing.get(key):
                    continue
                if key == "status" and existing.get(key) and existing.get(key) != "Draft":
                    continue
                merged[key] = value
            rows[i] = merged
            outcome = "updated"
            break
    else:
        rows.append(row)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=columns, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)
    return outcome


# ---------------------------------------------------------------------------
# Template population (Mode 1)
# ---------------------------------------------------------------------------

def _resolve_value(rfi_data: dict, field: str) -> str:
    """Resolve a field name to its value from the RFI data dict.

    Handles nested keys like 'from.name' and 'from.company'.
    """
    if "." in field:
        parts = field.split(".", 1)
        sub = rfi_data.get(parts[0], {})
        if isinstance(sub, dict):
            return str(sub.get(parts[1], ""))
        return ""

    val = rfi_data.get(field, "")
    if isinstance(val, list):
        return "\n".join(f"{i+1}. {item}" for i, item in enumerate(val))
    return str(val)


def _set_cell_text_preserve_format(cell, text: str):
    """Replace cell text while preserving the first run's formatting."""
    para = cell.paragraphs[0]
    if para.runs:
        for run in para.runs[1:]:
            run.text = ""
        para.runs[0].text = text
    else:
        para.text = text


def _replace_placeholder_in_paragraphs(paragraphs, search_text: str, value: str):
    """Find a placeholder string in paragraphs and replace with value."""
    for para in paragraphs:
        full_text = para.text
        if search_text not in full_text:
            continue
        # Replace across runs
        if para.runs:
            combined = "".join(r.text for r in para.runs)
            if search_text in combined:
                new_text = combined.replace(search_text, value)
                para.runs[0].text = new_text
                for run in para.runs[1:]:
                    run.text = ""
        else:
            para.text = full_text.replace(search_text, value)
        return True
    return False


def populate_template(template_path: str, mapping: dict, rfi_data: dict,
                      output_path: str):
    """Populate a .docx template using the field mapping."""
    if not HAS_DOCX:
        print("python-docx not installed. Install: pip install python-docx",
              file=sys.stderr)
        sys.exit(1)

    doc = Document(template_path)

    for entry in mapping.get("field_mappings", []):
        field = entry["field"]
        value = _resolve_value(rfi_data, field)
        map_type = entry["type"]

        if map_type == "table_cell":
            tbl_idx = entry["table_index"]
            row_idx = entry["row"]
            col_idx = entry["col"]
            if tbl_idx < len(doc.tables):
                table = doc.tables[tbl_idx]
                if row_idx < len(table.rows) and col_idx < len(table.columns):
                    cell = table.cell(row_idx, col_idx)
                    _set_cell_text_preserve_format(cell, value)

        elif map_type == "placeholder":
            search = entry["search_text"]
            # Search paragraphs in body
            found = _replace_placeholder_in_paragraphs(doc.paragraphs,
                                                       search, value)
            # Also search table cells
            if not found:
                for table in doc.tables:
                    for row in table.rows:
                        for cell in row.cells:
                            if _replace_placeholder_in_paragraphs(
                                    cell.paragraphs, search, value):
                                found = True
                                break
                        if found:
                            break
                    if found:
                        break

        elif map_type == "content_control":
            # python-docx doesn't natively support content controls,
            # but we can search the underlying XML for tagged SDTs
            tag = entry.get("tag", "")
            _fill_content_control(doc, tag, value)

    doc.save(output_path)
    return output_path


def _fill_content_control(doc, tag: str, value: str):
    """Fill a structured document tag (content control) by its tag name.

    Walks the document XML to find <w:sdt> elements with matching
    <w:tag w:val="..."/> and replaces the text content.
    """
    from docx.oxml.ns import qn

    for sdt in doc.element.iter(qn("w:sdt")):
        pr = sdt.find(qn("w:sdtPr"))
        if pr is None:
            continue
        tag_elem = pr.find(qn("w:tag"))
        if tag_elem is not None and tag_elem.get(qn("w:val")) == tag:
            # Find the content element and replace text
            content = sdt.find(qn("w:sdtContent"))
            if content is not None:
                for p in content.iter(qn("w:p")):
                    for r in p.iter(qn("w:r")):
                        for t in r.iter(qn("w:t")):
                            t.text = value
                            return


def hash_template(template_path: str) -> str:
    """SHA-256 hash of the template file for change detection."""
    h = hashlib.sha256()
    with open(template_path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()


# ---------------------------------------------------------------------------
# Generic document generation (Mode 2 — fallback when no template)
# ---------------------------------------------------------------------------

def generate_generic_docx(rfi_data: dict, output_path: str):
    """Generate a standard RFI Word document from scratch."""
    if not HAS_DOCX:
        print("python-docx not installed. Install: pip install python-docx",
              file=sys.stderr)
        sys.exit(1)

    doc = Document()

    style = doc.styles["Normal"]
    style.font.name = "Calibri"
    style.font.size = Pt(11)

    title = doc.add_heading("REQUEST FOR INFORMATION", level=1)
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER

    doc.add_paragraph()

    fields = [
        ("Project:", rfi_data.get("project_name", "")),
        ("Project No:", rfi_data.get("project_number", "")),
        ("RFI No:", rfi_data.get("rfi_number", "TBD")),
        ("Date:", rfi_data.get("date", date.today().isoformat())),
        ("From:",
         f"{rfi_data['from']['company']} — {rfi_data['from']['name']}"),
        ("To:",
         f"{rfi_data['to']['company']} — {rfi_data['to']['name']}"),
    ]
    if rfi_data.get("date_needed"):
        fields.append(("Response Needed By:", rfi_data["date_needed"]))

    # Header fields table
    header_table = doc.add_table(rows=len(fields), cols=2)
    header_table.style = "Table Grid"

    for i, (label, value) in enumerate(fields):
        cell_label = header_table.cell(i, 0)
        cell_value = header_table.cell(i, 1)
        cell_label.text = label
        cell_value.text = value
        for paragraph in cell_label.paragraphs:
            for run in paragraph.runs:
                run.bold = True

    doc.add_paragraph()

    # Subject / Spec / Drawing Ref
    for label, key, default in [
        ("Subject: ", "subject", ""),
        ("Spec Section: ", "spec_section", "N/A"),
        ("Drawing Ref: ", "drawing_ref", ""),
    ]:
        para = doc.add_paragraph()
        run = para.add_run(label)
        run.bold = True
        para.add_run(rfi_data.get(key, default))

    doc.add_paragraph()

    # Content sections
    for heading, key in [
        ("DESCRIPTION", "description"),
        ("SUGGESTED RESOLUTION", "suggested_resolution"),
        ("IMPACT IF NOT RESOLVED", "impact"),
    ]:
        doc.add_heading(heading, level=2)
        doc.add_paragraph(rfi_data.get(key, ""))

    # Attachments
    attachments = rfi_data.get("attachments", [])
    if attachments:
        doc.add_heading("ATTACHMENTS", level=2)
        for i, attachment in enumerate(attachments, 1):
            doc.add_paragraph(f"{i}. {attachment}")

    # Response section (blank for A/E)
    doc.add_paragraph()
    doc.add_paragraph("_" * 60)
    doc.add_heading("RESPONSE (to be completed by design professional)",
                    level=2)
    doc.add_paragraph()
    doc.add_paragraph("Response:")
    doc.add_paragraph()
    doc.add_paragraph()

    resp_table = doc.add_table(rows=3, cols=2)
    resp_table.style = "Table Grid"
    for i, (label, value) in enumerate([
        ("Responded By:", ""),
        ("Date:", ""),
        ("Cost Impact:", "\u2610 Yes  \u2610 No  \u2610 TBD"),
    ]):
        resp_table.cell(i, 0).text = label
        resp_table.cell(i, 1).text = value

    if rfi_data.get("notice_disclaimer", True):
        doc.add_paragraph()
        note = doc.add_paragraph().add_run(NOT_A_NOTICE)
        note.italic = True
        note.font.size = Pt(9)

    doc.save(output_path)
    return output_path


# ---------------------------------------------------------------------------
# Plaintext fallback
# ---------------------------------------------------------------------------

def generate_plaintext(rfi_data: dict) -> str:
    """Generate plaintext RFI for environments without python-docx."""
    lines = [
        "REQUEST FOR INFORMATION",
        "=" * 50,
        "",
        f"Project:      {rfi_data.get('project_name', '')}",
        f"Project No:   {rfi_data.get('project_number', '')}",
        f"RFI No:       {rfi_data.get('rfi_number', 'TBD')}",
        f"Date:         {rfi_data.get('date', '')}",
        f"From:         {rfi_data['from']['company']} — "
        f"{rfi_data['from']['name']}",
        f"To:           {rfi_data['to']['company']} — "
        f"{rfi_data['to']['name']}",
        "",
        f"Subject:      {rfi_data.get('subject', '')}",
        f"Spec Section: {rfi_data.get('spec_section', 'N/A')}",
        f"Drawing Ref:  {rfi_data.get('drawing_ref', '')}",
        f"Needed By:    {rfi_data.get('date_needed', '')}",
        "",
        "DESCRIPTION:",
        rfi_data.get("description", ""),
        "",
        "SUGGESTED RESOLUTION:",
        rfi_data.get("suggested_resolution", ""),
        "",
        "IMPACT IF NOT RESOLVED:",
        rfi_data.get("impact", ""),
        "",
    ]
    attachments = rfi_data.get("attachments", [])
    if attachments:
        lines.append("ATTACHMENTS:")
        for i, a in enumerate(attachments, 1):
            lines.append(f"  {i}. {a}")
    if rfi_data.get("notice_disclaimer", True):
        lines += ["", NOT_A_NOTICE]
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main():
    for stream in (sys.stdout, sys.stderr):  # a Windows pipe is cp1252: the arrow below would raise
        try:
            stream.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass
    parser = argparse.ArgumentParser(
        description="Generate RFI document (template or generic)")
    parser.add_argument("--data", dest="input",
                        help="JSON file with RFI field data")
    parser.add_argument("--template",
                        help="Path to firm's .docx RFI template")
    parser.add_argument("--mapping",
                        help="JSON file with template field mapping")
    parser.add_argument("--output", required=True,
                        help="Output file path (.docx)")
    parser.add_argument("--register",
                        help="CSV RFI log to add this RFI's row to (or update it in)")

    args = parser.parse_args()

    # Load RFI data
    if args.input:
        with open(args.input, encoding="utf-8") as f:
            rfi_data = json.load(f)
    else:
        print("ERROR: --data is required", file=sys.stderr)
        sys.exit(1)

    output = safe_output_path(args.output)

    if args.template and args.mapping:
        # Template mode: populate user's template
        with open(args.mapping, encoding="utf-8") as f:
            mapping = json.load(f)
        populate_template(args.template, mapping, rfi_data, str(output))
        print(f"RFI populated from template → {output}", file=sys.stderr)

    elif output.suffix == ".docx" or str(output).endswith(".docx"):
        # Generic mode: build from scratch
        generate_generic_docx(rfi_data, str(output))
        print(f"RFI document (generic) → {output}", file=sys.stderr)

    else:
        # Plaintext fallback
        text = generate_plaintext(rfi_data)
        with open(output, "w", encoding="utf-8") as f:
            f.write(text)
        print(f"RFI plaintext → {output}", file=sys.stderr)

    if args.register:
        outcome = update_register(args.register, rfi_data)
        print(f"RFI log row {outcome} → {args.register}", file=sys.stderr)

    # JSON to stdout for pipeline use
    print(json.dumps(rfi_data, indent=2))


if __name__ == "__main__":
    main()