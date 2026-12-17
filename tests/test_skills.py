"""Tests for the skills, rules and templates as text: structure, references, tool-neutral wording."""

import re
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SKILLS = sorted(p.parent for p in (REPO / "skills").glob("*/SKILL.md"))
# The tool-neutral core: tool-specific names belong in adapters/ (AGENTS.md, "Principles").
CORE = [*SKILLS, REPO / "rules", REPO / "templates"]
CORE_FILES = sorted(
    f for d in CORE for f in ([d] if d.is_file() else d.rglob("*")) if f.is_file() and f.suffix == ".md"
)
# Skill text reaches the plugin through this variable in every tool the design plans for.
ALLOWED = "${CLAUDE_PLUGIN_ROOT}"
TOOL_NAMES = re.compile(
    r"Claude|CLAUDE|AskUserQuestion|EnterWorktree|Sonnet|Haiku|Opus|subagent|(?<![\w:])/(compact|clear)\b"
)
# Skills a project runs inside an existing meta, so they read its overlay; these run before one exists.
NO_OVERLAY = {"init", "adopt"}


def frontmatter(path):
    text = path.read_text(encoding="utf-8")
    m = re.match(r"---\n(.*?)\n---\n", text, re.S)
    return dict(re.findall(r"^(\w+): (.*)$", m.group(1), re.M)) if m else {}


class SkillsTest(unittest.TestCase):
    def test_frontmatter(self):
        for skill in SKILLS:
            with self.subTest(skill=skill.name):
                meta = frontmatter(skill / "SKILL.md")
                self.assertEqual(meta.get("name"), skill.name)
                self.assertGreater(len(meta.get("description", "")), 50)
                self.assertIn(f"/pm:{skill.name}", meta["description"])

    def test_reads_overlay(self):
        for skill in SKILLS:
            if skill.name in NO_OVERLAY:
                continue
            with self.subTest(skill=skill.name):
                self.assertIn(f"`.pm/overlays/{skill.name}.md`", (skill / "SKILL.md").read_text())

    def test_tool_neutral(self):
        for f in CORE_FILES:
            text = f.read_text(encoding="utf-8").replace(ALLOWED, "")
            for n, line in enumerate(text.splitlines(), 1):
                with self.subTest(file=str(f.relative_to(REPO)), line=n):
                    self.assertIsNone(TOOL_NAMES.search(line), line)

    def test_plugin_paths_exist(self):
        for f in CORE_FILES:
            for rel in re.findall(re.escape(ALLOWED) + r"/([\w./-]+)", f.read_text(encoding="utf-8")):
                with self.subTest(file=str(f.relative_to(REPO)), path=rel):
                    self.assertTrue((REPO / rel.rstrip(".")).exists())

    def test_skill_references_exist(self):
        names = {s.name for s in SKILLS}
        for f in CORE_FILES:
            for name in re.findall(r"/pm:([a-z-]+)", f.read_text(encoding="utf-8")):
                with self.subTest(file=str(f.relative_to(REPO)), skill=name):
                    self.assertIn(name, names)


if __name__ == "__main__":
    unittest.main()
