"""tile_page.py: every tile fits the vision budget, the tiles cover the page with overlap, and the index is right."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import fitz  # PyMuPDF

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "pdf" / "tile_page.py"
sys.path.insert(0, str(ROOT / "scripts" / "pdf"))
import tile_page  # noqa: E402


class Math(unittest.TestCase):
    def test_small_page_is_one_tile(self):
        self.assertEqual(tile_page.grid(1200, 900, 1500, 0.08), (1, 1))

    def test_every_tile_fits(self):
        for w, h in [(8400, 6000), (3000, 1501), (12000, 9000), (1501, 1501)]:
            rows, cols = tile_page.grid(w, h, 1500, 0.08)
            for n, length in ((rows, h), (cols, w)):
                (a, b) = tile_page.spans(n, 0.08)[0]
                self.assertLessEqual((b - a) * length, 1500 + 1, (w, h, n))

    def test_spans_cover_and_overlap(self):
        for n in range(2, 8):
            s = tile_page.spans(n, 0.1)
            self.assertEqual(s[0][0], 0.0)
            self.assertEqual(s[-1][1], 1.0)
            for (a1, b1), (a2, b2) in zip(s, s[1:]):
                self.assertLess(a2, b1, "consecutive tiles must overlap")


class Run(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.pdf = self.root / "A-101.pdf"
        doc = fitz.open()
        page = doc.new_page(width=42 * 72, height=30 * 72)  # a 30x42 sheet, landscape
        page.insert_text((2800, 2100), "A-101 FIRST FLOOR PLAN", fontsize=14)
        doc.save(str(self.pdf))
        doc.close()

    def test_full_sheet(self):
        out = self.root / ".construction" / "skills" / "plan-reader" / "tiles" / "A-101"
        r = subprocess.run([sys.executable, str(SCRIPT), str(self.pdf), "1", "--output-dir", str(out)],
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        index = json.loads((out / "tiles.json").read_text(encoding="utf-8"))
        self.assertEqual(index["page_size_in"], [42.0, 30.0])
        self.assertGreater(index["rows"] * index["cols"], 1)
        self.assertEqual(len(index["tiles"]), index["rows"] * index["cols"])
        for t in index["tiles"]:
            self.assertTrue((out / t["file"]).is_file())
            self.assertLessEqual(max(t["px"]), 1501)
        self.assertEqual(index["tiles"][-1]["box"][2:], [1.0, 1.0])
        ov = fitz.Pixmap(str(out / "overview.png"))
        self.assertLessEqual(max(ov.width, ov.height), 1500)

    def test_region(self):
        out = self.root / "tiles"
        r = subprocess.run([sys.executable, str(SCRIPT), str(self.pdf), "1", "--output-dir", str(out),
                            "--region", "0.65,0.8,1,1", "--dpi", "300"], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        index = json.loads((out / "tiles.json").read_text(encoding="utf-8"))
        boxes = [t["box"] for t in index["tiles"]]
        self.assertTrue(all(b[0] >= 0.65 and b[1] >= 0.8 for b in boxes))

    def test_bad_page(self):
        r = subprocess.run([sys.executable, str(SCRIPT), str(self.pdf), "3", "--output-dir", str(self.root / "x")],
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 1)
        self.assertIn("out of range", r.stderr)


if __name__ == "__main__":
    unittest.main()
