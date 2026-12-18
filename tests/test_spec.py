"""Tests for docs/spec.md: requirement IDs, wording, and their links to tests (docs/spec.md, "Conventions")."""

import re
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SPEC = REPO / "docs" / "spec.md"
ID = r"REQ-[A-Z]+-\d{3}"
LINE = re.compile(rf"- \*\*({ID})\*\* ([^:]+): (.+)")
KEYWORDS = re.compile(r"\b(MUST|SHOULD|MAY)\b")


def requirements():
    """{id: (name, statement)} from the spec's requirement lines."""
    out = {}
    for line in SPEC.read_text(encoding="utf-8").splitlines():
        m = LINE.match(line)
        if m:
            out.setdefault(m.group(1), []).append((m.group(2), m.group(3)))
    return out


def citations():
    """{id: [test files]} from `# REQ-...` comments in the tests."""
    out = {}
    for f in sorted((REPO / "tests").glob("test_*.py")):
        if f.name == Path(__file__).name:
            continue
        for line in f.read_text(encoding="utf-8").splitlines():
            if line.strip().startswith("#"):
                for rid in re.findall(ID, line):
                    out.setdefault(rid, []).append(f.name)
    return out


class SpecTest(unittest.TestCase):
    def setUp(self):
        self.reqs = requirements()
        self.cited = citations()

    def test_ids_unique(self):
        for rid, entries in self.reqs.items():
            with self.subTest(id=rid):
                self.assertEqual(len(entries), 1)

    def test_every_requirement_line_parses(self):
        for n, line in enumerate(SPEC.read_text(encoding="utf-8").splitlines(), 1):
            if line.startswith("- **REQ-"):
                with self.subTest(line=n):
                    self.assertRegex(line, LINE)

    def test_statements_use_keywords(self):
        for rid, [(name, text)] in self.reqs.items():
            with self.subTest(id=rid):
                self.assertRegex(text, KEYWORDS)

    def test_every_requirement_verified(self):
        for rid, [(name, text)] in self.reqs.items():
            if "(withdrawn" in name or "Verified by review:" in text:
                continue
            with self.subTest(id=rid, name=name):
                self.assertIn(rid, self.cited, "no test cites it, and it isn't marked 'Verified by review:'")

    def test_citations_exist(self):
        for rid, files in self.cited.items():
            with self.subTest(id=rid, files=files):
                self.assertIn(rid, self.reqs)
                self.assertNotIn("(withdrawn", self.reqs[rid][0][0])


if __name__ == "__main__":
    unittest.main()
