"""Tests for scripts/pm, run against copies of the fixture projects in tests/fixtures/."""

import datetime
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
PM = REPO / "scripts" / "pm"
FIXTURES = REPO / "tests" / "fixtures"
# Tests must not depend on the runner's git identity or signing setup.
GIT = ["git", "-c", "user.name=Test", "-c", "user.email=test@example.com", "-c", "commit.gpgsign=false"]


def pm(*args, cwd):
    return subprocess.run(
        [sys.executable, str(PM), *args], cwd=cwd, capture_output=True, text=True
    )


class ProjectTest(unittest.TestCase):
    """A committed copy of a fixture project in a temporary git repo."""

    fixture = "good"

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "project"
        shutil.copytree(FIXTURES / self.fixture, self.root)
        for args in (["init", "-q"], ["add", "-A"], ["commit", "-q", "-m", "fixture"]):
            subprocess.run(GIT + args, cwd=self.root, check=True)

    def write(self, rel, text):
        (self.root / rel).parent.mkdir(parents=True, exist_ok=True)
        (self.root / rel).write_text(text, encoding="utf-8")

    def edit(self, rel, old, new):
        path = self.root / rel
        text = path.read_text(encoding="utf-8")
        self.assertIn(old, text)
        path.write_text(text.replace(old, new, 1), encoding="utf-8")

    def commit(self):
        subprocess.run(GIT + ["commit", "-qam", "edit"], cwd=self.root, check=True)

    def check(self, *args):
        return pm("check", *args, cwd=self.root)

    def assertIssue(self, name, fragment):
        result = self.check()
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertIn(f"ISSUE [{name}]:", result.stdout)
        self.assertIn(fragment, result.stdout)


class CheckTest(ProjectTest):
    def test_good_fixture_passes(self):
        result = self.check()
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertEqual(result.stdout.strip(), "check: OK")

    def test_finds_root_from_a_subdirectory(self):
        result = pm("check", cwd=self.root / "projects" / "alpha")
        self.assertEqual(result.returncode, 0, result.stdout)

    def test_outside_a_project(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = pm("check", cwd=tmp)
        self.assertEqual(result.returncode, 2)
        self.assertIn("no pm.conf", result.stderr)

    def test_missing_readme(self):
        (self.root / "projects" / "gamma").mkdir()
        self.assertIssue("readme", "projects/gamma/ has no README.md")

    def test_invalid_status(self):
        self.edit("projects/alpha/README.md", "**Status:** in progress", "**Status:** sort of")
        self.assertIssue("statusLine", "invalid status 'sort of'")

    def test_missing_status(self):
        self.edit("projects/alpha/README.md", "**Status:** in progress\n", "")
        self.assertIssue("statusLine", "missing '**Status:**' line")

    def test_missing_section(self):
        self.edit("projects/alpha/README.md", "## Goal\n", "")
        self.assertIssue("sections", "missing section '## Goal'")

    def test_closed_project_needs_outcome(self):
        self.edit("projects/beta/README.md", "## Outcome\n", "")
        self.assertIssue("sections", "projects/beta/README.md: missing section '## Outcome'")

    def test_long_handoff(self):
        self.edit("projects/alpha/README.md", "- **Next:** build it.", "- line\n" * 14 + "- **Next:** build it.")
        self.assertIssue("handoffLines", "handoff notes are 17 lines (max 15)")

    def test_missing_status_row(self):
        self.write("projects/gamma/README.md", (FIXTURES / "good/projects/alpha/README.md").read_text())
        self.assertIssue("statusRow", "no row for projects/gamma")

    def test_row_without_project(self):
        self.edit("STATUS.md", "## Ideas\n", "## Ideas\n\n| [gamma](projects/gamma/README.md) | idea | | |\n")
        self.assertIssue("statusRow", "row for projects/gamma, which doesn't exist")

    def test_status_mismatch(self):
        self.edit("STATUS.md", "| in progress |", "| blocked     |")
        self.assertIssue("statusRow", "status mismatch for alpha")

    def test_long_status_notes(self):
        self.edit("STATUS.md", "Building; next: tests.", "x" * 251)
        self.assertIssue("statusNotes", "alpha row notes are 251 chars (max 250)")

    def test_waiting_only_in_readme(self):
        self.edit("STATUS.md", "- alpha: alex: review the design.\n", "")
        self.assertIssue("waitingOn", "has no '- alpha:' line")

    def test_waiting_only_in_status(self):
        self.edit("projects/alpha/README.md", "- **Waiting on:** alex: review the design.\n", "")
        self.assertIssue("waitingOn", "has no '**Waiting on:**' line")

    def test_last_updated_when_status_edited(self):
        self.edit("STATUS.md", "Building;", "Still building;")
        self.assertIssue("lastUpdated", "'Last updated' isn't")
        today = datetime.date.today().isoformat()
        self.edit("STATUS.md", "Last updated: 2026-01-01", f"Last updated: {today}")
        self.assertEqual(self.check().returncode, 0)

    def test_done_todo(self):
        self.edit("TODO.md", "- [ ]", "- [x]")
        self.assertIssue("todoDone", "TODO.md:3: done item")

    def test_long_todo(self):
        self.edit("TODO.md", "A small item.", "x" * 501)
        self.assertIssue("todoLines", "TODO.md:3:")

    def test_broken_link(self):
        self.edit("AGENTS.md", "[STATUS.md](STATUS.md)", "[STATUS.md](STATUSES.md)")
        self.assertIssue("links", "AGENTS.md: broken link 'STATUSES.md'")

    def test_links_in_code_are_ignored(self):
        self.edit("AGENTS.md", "see [", "see `[x](nowhere.md)` and [")
        self.assertEqual(self.check().returncode, 0)

    def test_root_relative_link(self):
        self.edit("projects/alpha/README.md", "## Goal\n", "## Goal\n\nSee [status](/STATUS.md).\n")
        self.assertEqual(self.check().returncode, 0)

    def test_tracked_file_deleted_from_worktree(self):
        (self.root / "AGENTS.md").unlink()
        result = self.check()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_done_tasks_note(self):
        self.edit("projects/alpha/README.md", "- [x] Design it.", "- [x] " + "x" * 2100)
        result = self.check()
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertIn("NOTE [doneTasks]:", result.stdout)

    def test_uncommitted_note(self):
        self.write("new.txt", "")
        self.assertIn("NOTE: uncommitted changes", self.check().stdout)


class LevelTest(ProjectTest):
    def setUp(self):
        super().setUp()
        self.edit("TODO.md", "- [ ]", "- [x]")

    def configure(self, *settings):
        for key, value in settings:
            subprocess.run(GIT + ["config", "-f", "pm.conf", key, value], cwd=self.root, check=True)

    def test_note_level(self):
        self.configure(("check.todoDone.level", "note"))
        result = self.check()
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertIn("NOTE [todoDone]:", result.stdout)

    def test_off_level(self):
        self.configure(("check.todoDone.level", "off"))
        result = self.check()
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertNotIn("todoDone", result.stdout)

    def test_local_config_overrides(self):
        self.write("pm.local.conf", "[check \"todoDone\"]\n\tlevel = off\n")
        self.assertEqual(self.check().returncode, 0)

    def test_max(self):
        self.configure(("check.todoLines.max", "5"))
        self.assertIssue("todoLines", "TODO.md:1:")

    def test_bad_max(self):
        self.configure(("check.todoLines.max", "lots"))
        result = self.check()
        self.assertEqual(result.returncode, 1)
        self.assertIn("check.todoLines.max must be a number", result.stderr)

    def test_malformed_config(self):
        self.write("pm.local.conf", "[check\n")
        result = self.check()
        self.assertEqual(result.returncode, 1)
        self.assertIn("pm: can't read pm.local.conf", result.stderr)
        self.assertNotIn("Traceback", result.stderr)

    def test_bad_level(self):
        self.configure(("check.todoDone.level", "loud"))
        result = self.check()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("must be error, note or off", result.stderr)


class InitTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)

    def init(self, *args):
        return pm("init", *args, cwd=self.tmp)

    def git_config(self, root, file, key):
        return subprocess.run(
            ["git", "config", "-f", str(root / file), key], capture_output=True, text=True
        ).stdout.strip()

    def test_skeleton_passes_check(self):
        root = self.tmp / "meta"
        result = self.init(str(root), "--name", "demo", "--person", "alex", "--person-name", "Alex")
        self.assertEqual(result.returncode, 0, result.stderr)
        for f in ("AGENTS.md", "STATUS.md", "DECISIONS.md", "TODO.md", ".gitignore", "pm.conf", ".pm/lessons.md"):
            self.assertTrue((root / f).is_file(), f)
        self.assertTrue((root / "projects").is_dir())
        self.assertIn("# demo", (root / "AGENTS.md").read_text())
        self.assertIn(f"Last updated: {datetime.date.today().isoformat()}", (root / "STATUS.md").read_text())
        self.assertEqual(self.git_config(root, "pm.conf", "project.name"), "demo")
        self.assertEqual(self.git_config(root, "pm.conf", "person.alex.role"), "owner")
        self.assertEqual(self.git_config(root, "pm.local.conf", "local.me"), "alex")
        subprocess.run(GIT + ["init", "-q"], cwd=root, check=True)
        result = pm("check", cwd=root)
        self.assertEqual(result.returncode, 0, result.stdout)

    def test_local_config_is_ignored(self):
        root = self.tmp / "meta"
        self.init(str(root), "--person", "alex")
        subprocess.run(GIT + ["init", "-q"], cwd=root, check=True)
        ignored = subprocess.run(["git", "check-ignore", "-q", "pm.local.conf"], cwd=root)
        self.assertEqual(ignored.returncode, 0)

    def test_name_defaults_to_directory(self):
        root = self.tmp / "home-infra"
        self.init(str(root))
        self.assertEqual(self.git_config(root, "pm.conf", "project.name"), "home-infra")

    def test_refuses_existing_project(self):
        root = self.tmp / "meta"
        self.init(str(root))
        result = self.init(str(root))
        self.assertEqual(result.returncode, 1)
        self.assertIn("already exists", result.stderr)

    def test_refuses_existing_meta_files(self):
        root = self.tmp / "meta"
        root.mkdir()
        (root / "STATUS.md").write_text("# Status\n")
        result = self.init(str(root))
        self.assertEqual(result.returncode, 1)
        self.assertIn("won't overwrite", result.stderr)
        self.assertEqual((root / "STATUS.md").read_text(), "# Status\n")

    def test_refuses_any_existing_template_file(self):
        root = self.tmp / "meta"
        root.mkdir()
        (root / "AGENTS.md").write_text("mine\n")
        result = self.init(str(root))
        self.assertEqual(result.returncode, 1)
        self.assertIn("AGENTS.md", result.stderr)
        self.assertFalse((root / "pm.conf").exists())

    def test_merges_existing_gitignore(self):
        root = self.tmp / "meta"
        root.mkdir()
        (root / ".gitignore").write_text("node_modules/\nraw/")
        result = self.init(str(root))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            (root / ".gitignore").read_text(), "node_modules/\nraw/\n.gitlock\npm.local.conf\n"
        )


class DevTest(unittest.TestCase):
    """pm dev, run from a copy of the plugin laid out as each install method leaves it."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.env = {**os.environ, "XDG_CONFIG_HOME": str(self.tmp / "config")}

    def dev(self, plugin, git_root=None, *args):
        if not (plugin / "scripts" / "pm").exists():
            (plugin / "scripts").mkdir(parents=True)
            shutil.copy(PM, plugin / "scripts" / "pm")
        if git_root is not None:
            subprocess.run(GIT + ["init", "-q"], cwd=git_root, check=True)
        result = subprocess.run(
            [sys.executable, str(plugin / "scripts" / "pm"), "dev", *args],
            capture_output=True, text=True, env=self.env,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout

    def test_checkout(self):
        plugin = self.tmp / "agentic-project-manager"
        self.assertTrue(self.dev(plugin, git_root=plugin).startswith("development:"))

    def test_not_a_checkout(self):
        self.assertTrue(self.dev(self.tmp / "pm").startswith("release:"))

    def test_plugin_cache(self):
        plugin = self.tmp / "plugins" / "cache" / "market" / "pm" / "0.1.0"
        self.assertTrue(self.dev(plugin, git_root=plugin).startswith("release:"))

    def test_subdirectory_of_a_checkout(self):
        plugin = self.tmp / "monorepo" / "pm"
        plugin.mkdir(parents=True)
        self.assertTrue(self.dev(plugin, git_root=plugin.parent).startswith("unsure:"))

    def test_recorded_answer(self):
        plugin = self.tmp / "monorepo" / "pm"
        plugin.mkdir(parents=True)
        self.dev(plugin, plugin.parent, "--record", "yes")
        self.assertTrue((self.tmp / "config" / "agentic-project-manager" / "config").is_file())
        self.assertTrue(self.dev(plugin).startswith("development:"))
        self.dev(plugin, None, "--record", "no")
        self.assertTrue(self.dev(plugin).startswith("release:"))


if __name__ == "__main__":
    unittest.main()
