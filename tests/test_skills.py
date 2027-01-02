"""Tests for the skills, rules and templates as text: structure, references, tool-neutral wording."""

import ast
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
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
    # REQ-PLAT-007
    def test_frontmatter(self):
        for skill in SKILLS:
            with self.subTest(skill=skill.name):
                meta = frontmatter(skill / "SKILL.md")
                self.assertEqual(meta.get("name"), skill.name)
                self.assertGreater(len(meta.get("description", "")), 50)
                self.assertIn(f"/pm:{skill.name}", meta["description"])

    # REQ-PLAT-012
    def test_description_has_no_angle_brackets(self):
        for skill in SKILLS:
            with self.subTest(skill=skill.name):
                self.assertNotRegex(frontmatter(skill / "SKILL.md")["description"], "[<>]")

    # REQ-RULE-002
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

    # REQ-PLAT-006
    def test_plugin_paths_exist(self):
        for f in CORE_FILES:
            for rel in re.findall(re.escape(ALLOWED) + r"/([\w./-]+)", f.read_text(encoding="utf-8")):
                with self.subTest(file=str(f.relative_to(REPO)), path=rel):
                    self.assertTrue((REPO / rel.rstrip(".")).exists())

    # REQ-PLAT-008
    def test_skill_references_exist(self):
        names = {s.name for s in SKILLS}
        for f in CORE_FILES:
            for name in re.findall(r"/pm:([a-z-]+)", f.read_text(encoding="utf-8")):
                with self.subTest(file=str(f.relative_to(REPO)), skill=name):
                    self.assertIn(name, names)



class CodeTest(unittest.TestCase):
    """The plugin's code and layout as a whole."""

    CODE = [REPO / "scripts" / "pm", REPO / "adapters" / "claude-code" / "hook.py"]

    # REQ-PLAT-002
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

    # REQ-PLAT-005
    def test_no_bin(self):
        self.assertFalse((REPO / "bin").exists())

    # REQ-RULE-001
    def test_core_rules_size(self):
        self.assertLess(len((REPO / "rules" / "core.md").read_bytes()), 5000)

    # REQ-PLAT-004
    def test_no_attribution(self):
        files = [*self.CODE, *CORE_FILES]
        for f in files:
            with self.subTest(file=str(f.relative_to(REPO))):
                self.assertNotRegex(f.read_text(encoding="utf-8"),
                                    r"user\.(name|email)|GIT_(AUTHOR|COMMITTER)_|Co-Authored-By|Signed-off-by")


class PythonDetectionTest(unittest.TestCase):
    """scripts/python and scripts/pm run directly, with only fake Pythons on the PATH."""

    WHICH = "import os; print(os.environ['PM_TEST_PY'])"

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.bin = Path(tmp.name)

    def fake(self, name, version_ok=True):
        # A wrapper around this Python that says which name ran it, or an older one that fails.
        body = f'PM_TEST_PY={name} exec "{sys.executable}" "$@"' if version_ok else "exit 1"
        f = self.bin / name
        f.write_text(f"#!/bin/sh\n{body}\n", encoding="utf-8")
        f.chmod(0o755)

    def run_with_path(self, *cmd):
        return subprocess.run(cmd, capture_output=True, text=True, env={**os.environ, "PATH": str(self.bin)})

    def launcher(self, *args):
        return self.run_with_path(shutil.which("sh"), str(REPO / "scripts" / "python"), *args)

    # REQ-PLAT-011
    def test_prefers_python3(self):
        self.fake("python3")
        self.fake("python")
        self.assertEqual(self.launcher("-c", self.WHICH).stdout, "python3\n")

    # REQ-PLAT-011
    def test_falls_back_to_python(self):
        self.fake("python")
        self.assertEqual(self.launcher("-c", self.WHICH).stdout, "python\n")

    # REQ-PLAT-011
    def test_skips_old_python3(self):
        self.fake("python3", version_ok=False)
        self.fake("python")
        self.assertEqual(self.launcher("-c", self.WHICH).stdout, "python\n")

    # REQ-PLAT-011
    def test_no_python(self):
        self.fake("python3", version_ok=False)
        for result in (self.launcher("-c", "pass"), self.run_with_path(str(REPO / "scripts" / "pm"), "--help")):
            with self.subTest(cmd=result.args[-2]):
                self.assertEqual(result.returncode, 127)
                self.assertIn("needs Python 3.9 or newer", result.stderr)

    # REQ-PLAT-011
    def test_pm_run_directly(self):
        self.fake("python3", version_ok=False)
        self.fake("python")
        link = self.bin / "pm"
        link.symlink_to(REPO / "scripts" / "pm")
        for pm in (REPO / "scripts" / "pm", link):
            with self.subTest(pm=str(pm)):
                result = self.run_with_path(str(pm), "--help")
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn("usage: pm", result.stdout)

    # REQ-PLAT-011
    def test_hooks_use_launcher(self):
        hooks = json.loads((REPO / "adapters" / "claude-code" / "hooks.json").read_text(encoding="utf-8"))
        commands = [h["command"] for groups in hooks["hooks"].values() for g in groups for h in g["hooks"]]
        self.assertTrue(commands)
        for c in commands:
            with self.subTest(command=c):
                self.assertTrue(c.startswith('sh "${CLAUDE_PLUGIN_ROOT}/scripts/python" '))


if __name__ == "__main__":
    unittest.main()
