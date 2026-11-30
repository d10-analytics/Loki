import hashlib
import re
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
LINE = re.compile(r"^SHA-256: ([0-9a-f]{64})$", re.MULTILINE)


class VendoredLinterTests(unittest.TestCase):
    def setUp(self):
        self.notice = (SCRIPTS / "ste_lint.PROVENANCE.md").read_text(encoding="utf-8")

    def test_notice_has_exactly_one_digest_line(self):
        self.assertEqual(len(re.findall(r"^SHA-256:", self.notice, re.MULTILINE)), 1)
        self.assertEqual(len(LINE.findall(self.notice)), 1)

    def test_copy_digest_matches_notice(self):
        actual = hashlib.sha256((SCRIPTS / "ste_lint.py").read_bytes()).hexdigest()
        self.assertEqual(actual, LINE.findall(self.notice)[0])


if __name__ == "__main__":
    unittest.main()
