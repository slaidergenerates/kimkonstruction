"""rfi_export.py: the generic .docx carries the needed-by date and the not-a-notice line; --register adds a row once."""
import csv
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from docx import Document

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills" / "rfi-drafter" / "scripts" / "rfi_export.py"

DATA = {
    "project_name": "Sample Clinic", "project_number": "2026-01", "rfi_number": "RFI-001",
    "date": "2026-12-09", "date_needed": "2026-12-16",
    "from": {"name": "PE", "company": "Example Builders"}, "to": {"name": "Project Architect", "company": "Example Architects"},
    "subject": "Door 104 hardware set: door schedule and 08 71 00 disagree",
    "spec_section": "08 71 00, 2.03.B", "drawing_ref": "Sheet A-601, Door Schedule, Door 104",
    "description": "The door schedule lists HW-3; 08 71 00 has no HW-3.", "suggested_resolution": "Use HW-2. Please confirm.",
    "impact": "Hardware order release is due 2026-12-20.", "attachments": ["A-601 crop"],
    "discipline": "Architecture", "issue_ids": ["ISS-2026-0001"],
}


def read_rows(path):
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


class Export(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.data = self.root / "rfi_draft.json"
        self.data.write_text(json.dumps(DATA), encoding="utf-8")

    def run_export(self, out, *extra):
        r = subprocess.run([sys.executable, str(SCRIPT), "--data", str(self.data), "--output", str(out), *extra],
                           capture_output=True, text=True, cwd=self.root)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        return r

    def test_docx_has_needed_by_and_disclaimer(self):
        out = self.root / "RFI-001.docx"
        self.run_export(out)
        doc = Document(str(out))
        cells = [c.text for t in doc.tables for row in t.rows for c in row.cells]
        self.assertIn("Response Needed By:", cells)
        self.assertIn("2026-12-16", cells)
        self.assertTrue(any("not a notice" in p.text for p in doc.paragraphs))

    def test_register_added_then_updated(self):
        log = self.root / "RFI Log.csv"
        self.run_export(self.root / "RFI-001.docx", "--register", str(log))
        rows = read_rows(log)
        self.assertEqual(len(rows), 1)
        self.assertEqual((rows[0]["rfi_no"], rows[0]["status"], rows[0]["date_needed"]), ("RFI-001", "Draft", "2026-12-16"))
        self.assertIn("A-601", rows[0]["references"])
        self.assertEqual(rows[0]["linked_records"], "ISS-2026-0001")

        # The team sends it, then the RFI is re-exported after an edit: the sent date and status survive.
        rows[0]["date_sent"], rows[0]["status"] = "2026-12-10", "Open"
        with log.open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            w.writeheader()
            w.writerows(rows)
        DATA2 = dict(DATA, subject="Door 104 hardware set (revised subject)")
        self.data.write_text(json.dumps(DATA2), encoding="utf-8")
        self.run_export(self.root / "RFI-001 rev.docx", "--register", str(log))
        rows = read_rows(log)
        self.assertEqual(len(rows), 1)
        self.assertEqual((rows[0]["date_sent"], rows[0]["status"]), ("2026-12-10", "Open"))
        self.assertIn("revised subject", rows[0]["subject"])

    def test_register_keeps_extra_columns(self):
        log = self.root / "log.csv"
        log.write_text("rfi_no,subject,ball_in_court\nRFI-000,Earlier,Architect\n", encoding="utf-8")
        self.run_export(self.root / "RFI-001.docx", "--register", str(log))
        rows = read_rows(log)
        self.assertEqual([r["rfi_no"] for r in rows], ["RFI-000", "RFI-001"])
        self.assertEqual(rows[0]["ball_in_court"], "Architect")


if __name__ == "__main__":
    unittest.main()
