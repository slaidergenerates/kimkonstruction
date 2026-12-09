"""check_review.py: the gate fails while state.yaml's status still names a step before routing."""
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills" / "submittal-review" / "scripts"))
import check_review  # noqa: E402


def status_gaps(status):
    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp)
        line = "" if status is None else f"status: {status}\n"
        (d / "state.yaml").write_text(f"submittal:\n  files: [sub.pdf]\n{line}", encoding="utf-8")
        result = check_review.check(d)
    return [g for g in result["gaps"] if g.startswith("state.yaml: status")]


class Status(unittest.TestCase):
    def test_stale_status_fails(self):
        gaps = status_gaps("intake")
        self.assertEqual(len(gaps), 1)
        self.assertIn("'routing'", gaps[0])

    def test_missing_status_fails(self):
        self.assertEqual(len(status_gaps(None)), 1)

    def test_routing_and_later_pass(self):
        for status in ("routing", "gate", "complete"):
            self.assertEqual(status_gaps(status), [], status)


if __name__ == "__main__":
    unittest.main()
