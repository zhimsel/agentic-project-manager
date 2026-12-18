"""Tests for the skills, rules and templates as text: structure, references, tool-neutral wording."""

import ast
import re
import sys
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
    # REQ-PLAT-005
    def test_frontmatter(self):
        for skill in SKILLS:
            with self.subTest(skill=skill.name):
                meta = frontmatter(skill / "SKILL.md")
                self.assertEqual(meta.get("name"), skill.name)
                self.assertGreater(len(meta.get("description", "")), 50)
                self.assertIn(f"/pm:{skill.name}", meta["description"])

    # REQ-SKILL-001
    def test_reads_overlay(self):
        for skill in SKILLS:
            if skill.name in NO_OVERLAY:
                continue
            with self.subTest(skill=skill.name):
                self.assertIn(f"`.pm/overlays/{skill.name}.md`", (skill / "SKILL.md").read_text())

    # REQ-PLAT-003
    def test_tool_neutral(self):
        for f in CORE_FILES:
            text = f.read_text(encoding="utf-8").replace(ALLOWED, "")
            for n, line in enumerate(text.splitlines(), 1):
                with self.subTest(file=str(f.relative_to(REPO)), line=n):
                    self.assertIsNone(TOOL_NAMES.search(line), line)

    # REQ-PLAT-004
    def test_plugin_paths_exist(self):
        for f in CORE_FILES:
            for rel in re.findall(re.escape(ALLOWED) + r"/([\w./-]+)", f.read_text(encoding="utf-8")):
                with self.subTest(file=str(f.relative_to(REPO)), path=rel):
                    self.assertTrue((REPO / rel.rstrip(".")).exists())

    # REQ-PLAT-005
    def test_skill_references_exist(self):
        names = {s.name for s in SKILLS}
        for f in CORE_FILES:
            for name in re.findall(r"/pm:([a-z-]+)", f.read_text(encoding="utf-8")):
                with self.subTest(file=str(f.relative_to(REPO)), skill=name):
                    self.assertIn(name, names)



class CodeTest(unittest.TestCase):
    """The plugin's code and layout as a whole."""

    CODE = [REPO / "scripts" / "pm", REPO / "adapters" / "claude-code" / "hook.py"]

    # REQ-PLAT-001
    @unittest.skipUnless(hasattr(sys, "stdlib_module_names"), "needs Python 3.10+ to list the standard library")
    def test_standard_library_only(self):
        for f in self.CODE:
            tree = ast.parse(f.read_text(encoding="utf-8"))
            names = {a.name.split(".")[0] for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
            names |= {n.module.split(".")[0] for n in ast.walk(tree) if isinstance(n, ast.ImportFrom) and n.module}
            with self.subTest(file=f.name):
                self.assertEqual(names - set(sys.stdlib_module_names), set())

    # REQ-PLAT-001
    def test_runs_only_git_and_python(self):
        for f in self.CODE:
            text = f.read_text(encoding="utf-8")
            self.assertNotRegex(text, r"os\.system|os\.popen|Popen|check_output|os\.exec")
            for call in re.findall(r"subprocess\.run\(\s*([^,]+)", text):
                with self.subTest(file=f.name, call=call):
                    self.assertRegex(call, r'^(\["git"|PM\b|\[sys\.executable)')

    # REQ-PLAT-002
    def test_no_bin(self):
        self.assertFalse((REPO / "bin").exists())

    # REQ-RULE-001
    def test_core_rules_size(self):
        self.assertLess(len((REPO / "rules" / "core.md").read_bytes()), 5000)

    # REQ-MULTI-003
    def test_no_attribution(self):
        files = [*self.CODE, *CORE_FILES]
        for f in files:
            with self.subTest(file=str(f.relative_to(REPO))):
                self.assertNotRegex(f.read_text(encoding="utf-8"),
                                    r"user\.(name|email)|GIT_(AUTHOR|COMMITTER)_|Co-Authored-By|Signed-off-by")


if __name__ == "__main__":
    unittest.main()
