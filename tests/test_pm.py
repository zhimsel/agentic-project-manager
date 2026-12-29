"""Tests for scripts/pm, run against copies of the fixture projects in tests/fixtures/."""

import datetime
import json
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
# Tests run inside the pre-commit hook too, where git's repo variables point at this repo.
for _var in ("GIT_DIR", "GIT_INDEX_FILE", "GIT_WORK_TREE", "GIT_COMMON_DIR", "GIT_PREFIX"):
    os.environ.pop(_var, None)
# Tests must not depend on the runner's git identity or signing setup.
GIT = ["git", "-c", "user.name=Test", "-c", "user.email=test@example.com", "-c", "commit.gpgsign=false"]
# The fixtures record the installed version, so they pass whatever the release.
INSTALLED = ".".join(
    json.loads((REPO / ".claude-plugin" / "plugin.json").read_text())["version"].split(".")[:2]
)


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
        subprocess.run(["git", "config", "-f", str(self.root / "pm.conf"), "plugin.version", INSTALLED], check=True)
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
    # REQ-CHK-003
    def test_good_fixture_passes(self):
        result = self.check()
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertEqual(result.stdout.strip(), "check: OK")

    # REQ-CONF-001
    def test_finds_root_from_a_subdirectory(self):
        result = pm("check", cwd=self.root / "workstreams" / "alpha")
        self.assertEqual(result.returncode, 0, result.stdout)

    # REQ-CONF-002
    def test_outside_a_project(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = pm("check", cwd=tmp)
        self.assertEqual(result.returncode, 2)
        self.assertIn("no pm.conf", result.stderr)

    # REQ-CHK-004
    def test_read_only_and_offline(self):
        subprocess.run(GIT + ["remote", "add", "origin", str(self.root.parent / "nowhere.git")], cwd=self.root, check=True)
        trace = self.root.parent / "trace"
        env = {**os.environ, "GIT_TRACE": str(trace)}
        result = subprocess.run([sys.executable, str(PM), "check"], cwd=self.root, capture_output=True, text=True, env=env)
        self.assertEqual(result.returncode, 0, result.stdout)
        status = subprocess.run(["git", "status", "--porcelain", "--ignored"], cwd=self.root,
                                capture_output=True, text=True).stdout
        self.assertEqual(status, "")
        self.assertNotRegex(trace.read_text(), r"\b(fetch|ls-remote|pull|push)\b")

    # REQ-CHK-005
    def test_missing_readme(self):
        (self.root / "workstreams" / "gamma").mkdir()
        self.assertIssue("readme", "workstreams/gamma/ has no README.md")

    # REQ-CHK-005
    def test_invalid_status(self):
        self.edit("workstreams/alpha/README.md", "**Status:** in progress", "**Status:** sort of")
        self.assertIssue("statusLine", "invalid status 'sort of'")

    # REQ-CHK-005
    def test_missing_status(self):
        self.edit("workstreams/alpha/README.md", "**Status:** in progress\n", "")
        self.assertIssue("statusLine", "missing '**Status:**' line")

    # REQ-CHK-006
    def test_missing_section(self):
        self.edit("workstreams/alpha/README.md", "## Goal\n", "")
        self.assertIssue("sections", "missing section '## Goal'")

    # REQ-CHK-006
    def test_closed_project_needs_outcome(self):
        self.edit("workstreams/beta/README.md", "## Outcome\n", "")
        self.assertIssue("sections", "workstreams/beta/README.md: missing section '## Outcome'")

    # REQ-CHK-007
    def test_long_handoff(self):
        self.edit("workstreams/alpha/README.md", "- **Next:** build it.", "- line\n" * 14 + "- **Next:** build it.")
        self.assertIssue("handoffLines", "handoff notes are 17 lines (max 15)")

    # REQ-CHK-010
    def test_missing_status_row(self):
        self.write("workstreams/gamma/README.md", (FIXTURES / "good/workstreams/alpha/README.md").read_text())
        self.assertIssue("statusRow", "no row for workstreams/gamma")

    # REQ-CHK-010
    def test_row_without_project(self):
        self.edit("STATUS.md", "## Ideas\n", "## Ideas\n\n| [gamma](workstreams/gamma/README.md) | idea | | |\n")
        self.assertIssue("statusRow", "row for workstreams/gamma, which doesn't exist")

    # REQ-CHK-010
    def test_status_mismatch(self):
        self.edit("STATUS.md", "| in progress |", "| blocked     |")
        self.assertIssue("statusRow", "status mismatch for alpha")

    # REQ-CHK-010
    def test_long_status_notes(self):
        self.edit("STATUS.md", "Building; next: tests.", "x" * 251)
        self.assertIssue("statusNotes", "alpha row notes are 251 chars (max 250)")

    # REQ-CHK-011
    def test_waiting_only_in_readme(self):
        self.edit("STATUS.md", "- alpha: alex: review the design.\n", "")
        self.assertIssue("waitingOn", "has no '- alpha:' line")

    # REQ-CHK-011
    def test_waiting_only_in_status(self):
        self.edit("workstreams/alpha/README.md", "- **Waiting on:** alex: review the design.\n", "")
        self.assertIssue("waitingOn", "has no '**Waiting on:**' line")

    # REQ-CHK-011
    def test_waiting_in_another_shape(self):
        self.edit("workstreams/alpha/README.md", "- **Waiting on:** alex:", "- **Waiting on alex:**")
        self.assertIssue("waitingOn", "write it as one '**Waiting on:**' line")
        self.edit("workstreams/alpha/README.md", "- **Waiting on alex:**", "## Waiting on alex\n\n-")
        self.assertIssue("waitingOn", "'## Waiting on alex'")

    # REQ-CHK-011
    def test_waiting_heading_in_another_shape(self):
        self.edit("STATUS.md", "## Waiting on\n", "## Waiting on others\n")
        self.assertIssue("waitingOn", "the heading is '## Waiting on'")

    # REQ-CHK-012
    def test_last_updated_when_status_edited(self):
        self.edit("STATUS.md", "Building;", "Still building;")
        self.assertIssue("lastUpdated", "'Last updated' isn't")
        today = datetime.date.today().isoformat()
        self.edit("STATUS.md", "Last updated: 2026-01-01", f"Last updated: {today}")
        self.assertEqual(self.check().returncode, 0)

    # REQ-CHK-013
    def test_done_todo(self):
        self.edit("TODO.md", "- [ ]", "- [x]")
        self.assertIssue("todoDone", "TODO.md:3: done item")

    # REQ-CHK-013
    def test_long_todo(self):
        self.edit("TODO.md", "A small item.", "x" * 501)
        self.assertIssue("todoLines", "TODO.md:3:")

    # REQ-CHK-015
    def test_broken_link(self):
        self.edit("AGENTS.md", "[STATUS.md](STATUS.md)", "[STATUS.md](STATUSES.md)")
        self.assertIssue("links", "AGENTS.md: broken link 'STATUSES.md'")

    # REQ-CHK-015
    def test_links_in_code_are_ignored(self):
        self.edit("AGENTS.md", "see [", "see `[x](nowhere.md)` and [")
        self.assertEqual(self.check().returncode, 0)

    # REQ-CHK-015
    def test_root_relative_link(self):
        self.edit("workstreams/alpha/README.md", "## Goal\n", "## Goal\n\nSee [status](/STATUS.md).\n")
        self.assertEqual(self.check().returncode, 0)

    # REQ-CHK-015
    def test_tracked_file_deleted_from_worktree(self):
        (self.root / "AGENTS.md").unlink()
        result = self.check()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    # REQ-CHK-008
    def test_done_tasks_note(self):
        self.edit("workstreams/alpha/README.md", "- [x] Design it.", "- [x] " + "x" * 2100)
        result = self.check()
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertIn("INFO [doneTasks]:", result.stdout)

    # REQ-CHK-017
    def test_uncommitted_note(self):
        self.write("new.txt", "")
        self.assertIn("INFO: uncommitted changes", self.check().stdout)


class DecisionsTest(ProjectTest):
    def decisions(self, index, entries):
        self.write("DECISIONS.md", "# Decisions\n\n## Index\n\n" + "".join(f"- {l}\n" for l in index)
                   + "\n## Decisions\n" + "".join(f"\n### {e}\n\nWhy.\n" for e in entries))

    # REQ-CHK-014 REQ-RULE-003
    def test_index_matches(self):
        self.decisions(["[Deploy from main](#deploy-from-main)"], ["Deploy from main"])
        self.assertEqual(self.check().returncode, 0, self.check().stdout)

    # REQ-CHK-014
    def test_date_in_heading(self):
        self.decisions(["[Deploy from main](#deploy-from-main-2026-11-29)"], ["Deploy from main (2026-11-29)"])
        self.assertIssue("decisions", "move the date to a '**Last changed:**' line")

    # REQ-CHK-014
    def test_entry_not_in_index(self):
        self.decisions([], ["Deploy from main"])
        self.assertIssue("decisions", "DECISIONS.md:8: entry isn't in the index")

    # REQ-CHK-014
    def test_index_without_entry(self):
        self.decisions(["[Old one](#old-one)"], [])
        self.assertIssue("decisions", "index links #old-one, which no entry has")

    # REQ-CHK-014 REQ-RULE-003
    def test_duplicate_names(self):
        self.decisions(["[Flux](#flux)"], ["Flux", "Flux"])
        self.assertIssue("decisions", "'Flux' has the same name as line")


class BareIdsTest(ProjectTest):
    # REQ-CHK-016
    def test_off_without_pattern(self):
        self.edit("AGENTS.md", "\n", "\nSee D3.\n")
        self.assertEqual(self.check().returncode, 0, self.check().stdout)

    # REQ-CHK-016 REQ-RULE-003
    def test_bare_ids(self):
        self.write("pm.conf", (self.root / "pm.conf").read_text() + '[check "bareIds"]\n\tpattern = [DW][0-9]{1,2}\n')
        self.edit("AGENTS.md", "\n", "\nDeploy from main (D3); [W2](x.md); `D4`; D21 and W9.\n")
        result = self.check()
        self.assertIn("D21 cited alone", result.stdout)
        self.assertIn("W9 cited alone", result.stdout)
        self.assertNotRegex(result.stdout, r"(D3|W2|D4) cited")


class LevelTest(ProjectTest):
    def setUp(self):
        super().setUp()
        self.edit("TODO.md", "- [ ]", "- [x]")

    def configure(self, *settings):
        for key, value in settings:
            subprocess.run(GIT + ["config", "-f", "pm.conf", key, value], cwd=self.root, check=True)

    # REQ-CHK-001
    def test_note_level(self):
        self.configure(("check.todoDone.level", "info"))
        result = self.check()
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertIn("INFO [todoDone]:", result.stdout)

    # REQ-CHK-001
    def test_off_level(self):
        self.configure(("check.todoDone.level", "off"))
        result = self.check()
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertNotIn("todoDone", result.stdout)

    # REQ-CONF-004
    def test_local_config_overrides(self):
        self.write("pm.local.conf", "[check \"todoDone\"]\n\tlevel = off\n")
        self.assertEqual(self.check().returncode, 0)

    # REQ-CHK-002
    def test_max(self):
        self.configure(("check.todoLines.max", "5"))
        self.assertIssue("todoLines", "TODO.md:1:")

    # REQ-CHK-002
    def test_bad_max(self):
        self.configure(("check.todoLines.max", "lots"))
        result = self.check()
        self.assertEqual(result.returncode, 1)
        self.assertIn("check.todoLines.max must be a number", result.stderr)

    # REQ-CONF-003
    def test_malformed_config(self):
        self.write("pm.local.conf", "[check\n")
        result = self.check()
        self.assertEqual(result.returncode, 1)
        self.assertIn("pm: can't read pm.local.conf", result.stderr)
        self.assertNotIn("Traceback", result.stderr)

    # REQ-CHK-001
    def test_bad_level(self):
        self.configure(("check.todoDone.level", "loud"))
        result = self.check()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("must be error, info or off", result.stderr)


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

    # REQ-INIT-001
    def test_skeleton_passes_check(self):
        root = self.tmp / "meta"
        result = self.init(str(root), "--name", "demo", "--person", "alex", "--person-name", "Alex")
        self.assertEqual(result.returncode, 0, result.stderr)
        for f in ("AGENTS.md", "STATUS.md", "DECISIONS.md", "TODO.md", ".gitignore", "pm.conf", ".pm/lessons.md"):
            self.assertTrue((root / f).is_file(), f)
        self.assertTrue((root / "workstreams").is_dir())
        self.assertIn("# demo", (root / "AGENTS.md").read_text())
        self.assertIn(f"Last updated: {datetime.date.today().isoformat()}", (root / "STATUS.md").read_text())
        self.assertEqual(self.git_config(root, "pm.conf", "project.name"), "demo")
        self.assertEqual(self.git_config(root, "pm.conf", "person.alex.role"), "owner")
        self.assertEqual(self.git_config(root, "pm.local.conf", "local.me"), "alex")
        subprocess.run(GIT + ["init", "-q"], cwd=root, check=True)
        result = pm("check", cwd=root)
        self.assertEqual(result.returncode, 0, result.stdout)

    # REQ-INIT-004
    def test_agents_md_only(self):
        root = self.tmp / "meta"
        self.assertEqual(self.init(str(root)).returncode, 0)
        self.assertTrue((root / "AGENTS.md").is_file())
        self.assertFalse((root / "CLAUDE.md").exists())
        core = (REPO / "rules" / "core.md").read_text().splitlines()[0]
        for f in root.rglob("*"):
            if f.is_file() and ".git" not in f.parts:
                self.assertNotIn(core, f.read_text(encoding="utf-8"), f)

    # REQ-INIT-006
    def test_no_machine_paths(self):
        root = self.tmp / "meta"
        self.assertEqual(self.init(str(root), "--person", "alex").returncode, 0)
        for f in root.rglob("*"):
            if f.is_file() and f.name != "pm.local.conf" and ".git" not in f.parts:
                text = f.read_text(encoding="utf-8")
                for path in (str(self.tmp), str(Path.home())):
                    self.assertNotIn(path, text, f)

    # REQ-INIT-005
    def test_local_config_is_ignored(self):
        root = self.tmp / "meta"
        self.init(str(root), "--person", "alex")
        subprocess.run(GIT + ["init", "-q"], cwd=root, check=True)
        ignored = subprocess.run(["git", "check-ignore", "-q", "pm.local.conf"], cwd=root)
        self.assertEqual(ignored.returncode, 0)

    # REQ-INIT-001
    def test_name_defaults_to_directory(self):
        root = self.tmp / "home-infra"
        self.init(str(root))
        self.assertEqual(self.git_config(root, "pm.conf", "project.name"), "home-infra")

    # REQ-INIT-002
    def test_refuses_existing_project(self):
        root = self.tmp / "meta"
        self.init(str(root))
        result = self.init(str(root))
        self.assertEqual(result.returncode, 1)
        self.assertIn("already exists", result.stderr)

    # REQ-INIT-002
    def test_refuses_existing_meta_files(self):
        root = self.tmp / "meta"
        root.mkdir()
        (root / "STATUS.md").write_text("# Status\n")
        result = self.init(str(root))
        self.assertEqual(result.returncode, 1)
        self.assertIn("won't overwrite", result.stderr)
        self.assertEqual((root / "STATUS.md").read_text(), "# Status\n")

    # REQ-INIT-002
    def test_refuses_any_existing_template_file(self):
        root = self.tmp / "meta"
        root.mkdir()
        (root / "AGENTS.md").write_text("mine\n")
        result = self.init(str(root))
        self.assertEqual(result.returncode, 1)
        self.assertIn("AGENTS.md", result.stderr)
        self.assertFalse((root / "pm.conf").exists())

    # REQ-INIT-005
    def test_merges_existing_gitignore(self):
        root = self.tmp / "meta"
        root.mkdir()
        (root / ".gitignore").write_text("node_modules/\nraw/")
        result = self.init(str(root))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            (root / ".gitignore").read_text(), "node_modules/\nraw/\n.gitlock\npm.local.conf\n"
        )

    # REQ-INIT-005
    def test_gitignore_rooted_lines_count(self):
        root = self.tmp / "meta"
        root.mkdir()
        (root / ".gitignore").write_text("/.gitlock\n/raw/\n")
        result = self.init(str(root))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual((root / ".gitignore").read_text(), "/.gitlock\n/raw/\npm.local.conf\n")

    # REQ-INIT-005
    def test_gitignore_keeps_negations(self):
        root = self.tmp / "meta"
        root.mkdir()
        (root / ".gitignore").write_text("raw/*\n!raw/keep/\n")
        result = self.init(str(root))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual((root / ".gitignore").read_text(), "raw/*\n!raw/keep/\n.gitlock\npm.local.conf\n")
        subprocess.run(GIT + ["init", "-q"], cwd=root, check=True)
        (root / "raw" / "keep").mkdir(parents=True)
        (root / "raw" / "keep" / "x").write_text("x")
        kept = subprocess.run(["git", "check-ignore", "-q", "raw/keep/x"], cwd=root)
        self.assertEqual(kept.returncode, 1)


class RemoteTest(ProjectTest):
    """The fixture project with a remote: a bare clone, and a second clone to push from."""

    def setUp(self):
        super().setUp()
        self.remote = self.root.parent / "remote.git"
        subprocess.run(GIT + ["clone", "-q", "--bare", str(self.root), str(self.remote)], check=True)
        subprocess.run(GIT + ["remote", "add", "origin", str(self.remote)], cwd=self.root, check=True)
        subprocess.run(GIT + ["fetch", "-q", "origin"], cwd=self.root, check=True)
        branch = subprocess.run(["git", "branch", "--show-current"], cwd=self.root,
                                capture_output=True, text=True).stdout.strip()
        subprocess.run(GIT + ["branch", "-q", "-u", f"origin/{branch}"], cwd=self.root, check=True)

    def push_from_elsewhere(self):
        other = self.root.parent / "other"
        subprocess.run(GIT + ["clone", "-q", str(self.remote), str(other)], check=True)
        (other / "TODO.md").write_text("# TODO\n\nSomeone else's edit.\n")
        subprocess.run(GIT + ["commit", "-qam", "elsewhere"], cwd=other, check=True)
        subprocess.run(GIT + ["push", "-q"], cwd=other, check=True)


class ContextTest(RemoteTest):
    def context(self, *args):
        result = pm("context", *args, cwd=self.root)
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout

    # REQ-CTX-001
    def test_rules_and_glossary(self):
        text = self.context("--adapter", "claude-code")
        self.assertIn("# pm core rules", text)
        self.assertIn("AskUserQuestion", text)
        self.assertNotIn("AskUserQuestion", self.context())

    # REQ-CTX-001
    def test_unknown_adapter(self):
        self.assertEqual(pm("context", "--adapter", "nope", cwd=self.root).returncode, 2)

    # REQ-CTX-001
    def test_who(self):
        self.assertIn("doesn't say who this machine acts for", self.context())
        self.write("pm.local.conf", "[local]\n\tme = alex\n")
        self.assertIn("acts for Alex (`alex`, owner)", self.context())

    # REQ-CTX-001
    def test_behind(self):
        self.push_from_elsewhere()
        self.assertIn("1 commit(s) behind", self.context())
        self.assertNotIn("behind", self.context("--no-fetch").replace("1 commit(s) behind", ""))

    # REQ-CTX-001
    def test_lessons(self):
        self.write(".pm/lessons.md", "# Lessons\n\n- project: did X; do Y\n")
        self.assertIn("1 open lesson(s)", self.context())

    # REQ-CTX-002
    def test_capped(self):
        self.write(".pm/lessons.md", "".join(f"- lesson {n}\n" for n in range(3000)))
        core = PM.parent.parent / "rules" / "core.md"
        self.assertLessEqual(len(self.context()), 10_000)
        self.assertTrue(core.read_text().strip() in self.context())


class SyncTest(RemoteTest):
    # REQ-CTX-003
    def test_up_to_date(self):
        result = pm("sync", cwd=self.root)
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertIn("up to date", result.stdout)

    # REQ-CTX-003
    def test_fast_forwards(self):
        self.push_from_elsewhere()
        result = pm("sync", cwd=self.root)
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertIn("fast-forwarded 1", result.stdout)
        self.assertIn("Someone else's edit.", (self.root / "TODO.md").read_text())

    # REQ-CTX-003
    def test_diverged(self):
        self.push_from_elsewhere()
        self.edit("AGENTS.md", "#", "# x")
        self.commit()
        result = pm("sync", cwd=self.root)
        self.assertEqual(result.returncode, 1)
        self.assertIn("1 ahead and 1 behind", result.stdout)


class DirtyTest(RemoteTest):
    # REQ-CTX-004
    def test_clean(self):
        result = pm("dirty", cwd=self.root)
        self.assertEqual((result.returncode, result.stdout), (0, ""))

    # REQ-CTX-004
    def test_uncommitted(self):
        self.edit("TODO.md", "#", "# x")
        result = pm("dirty", cwd=self.root)
        self.assertEqual(result.returncode, 1)
        self.assertIn("uncommitted", result.stdout)

    # REQ-CTX-004
    def test_unpushed(self):
        self.edit("TODO.md", "#", "# x")
        self.commit()
        result = pm("dirty", cwd=self.root)
        self.assertEqual(result.returncode, 1)
        self.assertIn("1 meta commit(s) not pushed", result.stdout)


class BranchesTest(ProjectTest):
    # REQ-CHK-009
    def test_columns(self):
        self.edit("workstreams/alpha/README.md", "| main     | open  |", "| open  |")
        self.assertIssue("branches", "5 columns")

    # REQ-CHK-009
    def test_unknown_repo(self):
        self.edit("workstreams/alpha/README.md", "| code | alpha-build", "| nope | alpha-build")
        self.assertIssue("branches", "repo 'nope'")

    # REQ-CHK-009
    def test_state(self):
        self.edit("workstreams/alpha/README.md", "| open  |", "| wip   |")
        self.assertIssue("branches", "state 'wip'")


class AdoptSurveyTest(unittest.TestCase):
    """An existing, pre-pm project: home-grown files the survey should map."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "old"
        files = {
            "CLAUDE.md": "# Rules\n",
            "STATUS.md": "# Status\n",
            "DECISIONS.md": "# Decisions\n\n### D1: Meta lives apart (2026-01-02)\n\n### D2: Deploy from main\n",
            "workstreams/web/README.md": "# web\n\n**Waiting on Alex:** a review\n\n- **Branches:** `feature` in code\n",
            ".agent/skills/subproject/SKILL.md": "---\nname: subproject\n---\n",
            ".agent/skills/handoff/SKILL.md": "---\nname: handoff\n---\n",
        }
        for rel, text in files.items():
            (self.root / rel).parent.mkdir(parents=True, exist_ok=True)
            (self.root / rel).write_text(text, encoding="utf-8")
        for args in (["init", "-q"], ["add", "-A"], ["commit", "-q", "-m", "old"]):
            subprocess.run(GIT + args, cwd=self.root, check=True)

    def survey(self):
        result = pm("adopt", "--survey", str(self.root), cwd=self.root)
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout

    # REQ-ADOPT-002
    def test_layout(self):
        out = self.survey()
        self.assertIn("- `STATUS.md`: present", out)
        self.assertIn("- `pm.conf`: missing", out)
        self.assertIn("Not in pm's layout: `.agent/`, `CLAUDE.md`", out)

    # REQ-ADOPT-002
    def test_skills(self):
        out = self.survey()
        self.assertIn("- `.agent/skills/handoff` (pm has a skill of this name)", out)
        self.assertIn("- `.agent/skills/subproject`\n", out)

    # REQ-ADOPT-002
    def test_content(self):
        out = self.survey()
        self.assertIn("2 numbered decision(s)", out)
        self.assertIn("1 file(s) list branches in prose", out)
        self.assertIn("1 file(s) have a `**Waiting on <someone>:**` line", out)

    # REQ-ADOPT-002
    def test_checks_as_adopted(self):
        out = self.survey()
        self.assertIn("- `statusLine` (error): 1", out)
        self.assertIn("workstreams/web/README.md: missing '**Status:**' line", out)

    # REQ-ADOPT-002
    def test_checks_with_nothing_to_check(self):
        self.assertIn("- Found nothing to check: `branches`, `decisions`, `links`.", self.survey())

    # REQ-ADOPT-002
    def test_git(self):
        self.assertIn("upstream `none`", self.survey())
        (self.root / "notes.md").write_text("new\n")
        self.assertIn("1 uncommitted path(s)", self.survey())

    # REQ-ADOPT-002
    def test_linked_worktree(self):
        subprocess.run(GIT + ["branch", "meta"], cwd=self.root, check=True)
        wt = self.root.parent / "old.meta"
        subprocess.run(GIT + ["worktree", "add", "-q", str(wt), "meta"], cwd=self.root, check=True)
        result = pm("adopt", "--survey", str(wt), cwd=wt)
        self.assertIn("likely meta mode `branch`", result.stdout)

    # REQ-ADOPT-001
    def test_read_only(self):
        self.survey()
        status = subprocess.run(["git", "status", "--porcelain", "--ignored"], cwd=self.root,
                                capture_output=True, text=True).stdout
        self.assertEqual(status, "")

    # REQ-ADOPT-003
    def test_plan_in_project(self):
        result = subprocess.run([sys.executable, str(PM), "adopt", "--plan", str(self.root)],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(Path(result.stdout.strip()), self.root.resolve() / ".pm" / "adopt" / "plan.md")
        self.assertFalse((self.root / ".pm" / "adopt").exists())

    # REQ-INIT-003
    def test_init_keep_existing(self):
        result = pm("init", str(self.root), "--keep-existing", cwd=self.root)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual((self.root / "STATUS.md").read_text(), "# Status\n")
        self.assertTrue((self.root / "AGENTS.md").is_file())
        self.assertTrue((self.root / "pm.conf").is_file())


class PushPolicyTest(ProjectTest):
    """`pm push-policy`: pushBranch rules, local before shared, then the repo's `push`."""

    def policy(self, branch, repo="code"):
        return pm("push-policy", repo, branch, cwd=self.root)

    def rules(self, text):
        self.edit("pm.conf", '[repo "code"]\n', '[repo "code"]\n' + text)

    # REQ-CONF-006
    def test_default_is_ask(self):
        result = self.policy("main")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(result.stdout.startswith("ask ("))

    # REQ-CONF-006
    def test_repo_push_is_every_branchs_default(self):
        self.rules("\tpush = always\n")
        self.assertTrue(self.policy("feature/x").stdout.startswith("always ("))

    # REQ-CONF-006
    def test_first_matching_rule_wins(self):
        self.rules("\tpush = never\n\tpushBranch = main ask\n\tpushBranch = feature/* always\n\tpushBranch = * never\n")
        self.assertTrue(self.policy("main").stdout.startswith("ask ("))
        self.assertTrue(self.policy("feature/a/b").stdout.startswith("always ("))
        self.assertTrue(self.policy("other").stdout.startswith("never (pm.conf: pushBranch = * never)"))

    # REQ-CONF-006
    def test_local_rules_come_first(self):
        self.rules("\tpushBranch = main ask\n\tpushBranch = * always\n")
        self.write("pm.local.conf", '[repo "code"]\n\tpushBranch = main always\n\tpushBranch = wip/* never\n')
        self.assertTrue(self.policy("main").stdout.startswith("always (pm.local.conf:"))
        self.assertTrue(self.policy("wip/x").stdout.startswith("never ("))
        self.assertTrue(self.policy("other").stdout.startswith("always (pm.conf:"))

    # REQ-CONF-006
    def test_dotted_repo_name(self):
        self.edit("pm.conf", '[repo "code"]', '[repo "co.de"]')
        self.write("pm.local.conf", '[repo "co.de"]\n\tpushBranch = main never\n')
        self.assertTrue(self.policy("main", repo="co.de").stdout.startswith("never ("))

    # REQ-CONF-006
    def test_malformed_rule(self):
        self.rules("\tpushBranch = main maybe\n")
        result = self.policy("main")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("pushBranch must be", result.stderr)

    # REQ-CONF-006
    def test_unknown_repo(self):
        self.assertEqual(self.policy("main", repo="nope").returncode, 2)


class FactsTest(ProjectTest):
    """The fixture with its `code` repo: a clone with a remote, and alpha's branch in a worktree."""

    def setUp(self):
        super().setUp()
        dev = self.root.parent
        self.remote = dev / "code.git"
        self.clone = dev / "code"
        self.write("pm.local.conf", f'[repo "code"]\n\tpath = {self.clone}\n')
        subprocess.run(GIT + ["init", "-q", "--bare", "-b", "main", str(self.remote)], check=True)
        subprocess.run(GIT + ["clone", "-q", str(self.remote), str(self.clone)], check=True, capture_output=True)
        self.code_git("checkout", "-q", "-b", "main")
        (self.clone / "README.md").write_text("# code\n\n## Usage\n")
        self.code_git("add", "-A")
        self.code_git("commit", "-qm", "init")
        self.code_git("push", "-q", "-u", "origin", "main")
        self.worktree = dev / "code.alpha-build"
        self.code_git("worktree", "add", "-q", "-b", "alpha-build", str(self.worktree))
        self.code_git("push", "-q", "-u", "origin", "alpha-build", cwd=self.worktree)

    def code_git(self, *args, cwd=None):
        return subprocess.run(GIT + list(args), cwd=cwd or self.clone, check=True,
                              capture_output=True, text=True).stdout

    def facts(self):
        return self.check("--facts")

    def assertFact(self, name, fragment, level="ISSUE"):
        result = self.facts()
        self.assertIn(f"{level} [{name}]:", result.stdout)
        self.assertIn(fragment, result.stdout)

    def handoff(self, text):
        self.edit("workstreams/alpha/README.md", "- **Next:** build it.", f"- **Next:** {text}")

    # REQ-FACT-003
    def test_clean(self):
        result = self.facts()
        self.assertEqual(result.returncode, 0, result.stdout)

    # REQ-CHK-009 REQ-FACT-003
    def test_cells_as_code_spans(self):
        self.edit("workstreams/alpha/README.md", "| code | alpha-build | main | main     |",
                  "| `code` | `alpha-build` | `main` | `main` |")
        result = self.facts()
        self.assertEqual(result.returncode, 0, result.stdout)

    # REQ-FACT-003
    def test_missing_worktree(self):
        self.code_git("worktree", "remove", str(self.worktree))
        self.assertFact("worktrees", "not checked out in")

    # REQ-FACT-003
    def test_missing_branch(self):
        self.edit("workstreams/alpha/README.md", "| code | alpha-build", "| code | gone       ")
        self.assertFact("worktrees", "no such branch")

    # REQ-FACT-005
    def test_unpushed(self):
        self.code_git("commit", "-q", "--allow-empty", "-m", "wip", cwd=self.worktree)
        self.assertFact("unpushed", "1 commit(s) not pushed")

    # REQ-FACT-005
    def test_gone_from_remote(self):
        self.code_git("push", "-q", "origin", "--delete", "alpha-build")
        self.code_git("branch", "-q", "--unset-upstream", "alpha-build")
        self.assertFact("remoteBranch", "not on the remote")

    # REQ-FACT-006
    def test_behind_base(self):
        self.write("pm.conf", (self.root / "pm.conf").read_text() + '[check "behindBase"]\n\tmax = 0\n')
        self.code_git("commit", "-q", "--allow-empty", "-m", "on main")
        self.code_git("push", "-q")
        self.assertFact("behindBase", "1 commits behind main")

    # REQ-FACT-007
    def test_open_branch_of_done_workstream(self):
        self.edit("workstreams/alpha/README.md", "**Status:** in progress", "**Status:** done")
        self.edit("STATUS.md", "| in progress |", "| done        |")
        self.assertFact("doneBranches", "the workstream is done")

    # REQ-FACT-008
    def test_unclaimed(self):
        self.code_git("branch", "stray")
        self.assertFact("unclaimed", "branch stray", level="INFO")
        self.assertEqual(self.facts().returncode, 0)

    # REQ-CONF-007
    def test_invalid_meta_mode(self):
        self.edit("pm.conf", "mode = separate", "mode = nested")
        result = self.check()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("meta.mode must be separate or branch", result.stderr)

    # REQ-FACT-013
    def test_meta_mode_branch_without_home(self):
        self.edit("pm.conf", "mode = separate", "mode = branch")
        self.commit()
        self.assertFact("metaMode", "no repo with a clone on this machine shares")

    # REQ-FACT-013 REQ-FACT-008
    def test_meta_as_a_branch_of_a_repo(self):
        self.code_git("fetch", "-q", str(self.root), "HEAD:meta")
        meta = self.root.parent / "code.meta"
        self.code_git("worktree", "add", "-q", str(meta), "meta")
        shutil.copy(self.root / "pm.local.conf", meta / "pm.local.conf")
        self.root = meta
        self.assertFact("metaMode", "the meta is a branch of code's repository")
        self.edit("pm.conf", "mode = separate", "mode = branch")
        self.commit()
        result = self.facts()
        self.assertNotIn("[metaMode]", result.stdout)
        # REQ-FACT-008: the meta's own branch isn't unclaimed work.
        self.assertNotIn("branch meta isn't", result.stdout)

    # REQ-FACT-009
    def test_hashes(self):
        real = self.code_git("rev-parse", "--short", "HEAD").strip()
        self.handoff(f"see `{real}`.")
        self.assertEqual(self.facts().returncode, 0, self.facts().stdout)
        self.edit("workstreams/alpha/README.md", f"`{real}`", "`deadbee`")
        self.assertFact("hashes", "commit deadbee")

    # REQ-FACT-009
    def test_other_hex_isnt_a_hash(self):
        self.handoff("device `0123456789abcdef`, checksum `" + "d41d8cd98f00b204e9800998ecf8427e" + "`.")
        self.assertEqual(self.facts().returncode, 0, self.facts().stdout)

    # REQ-FACT-009
    def test_all_digits_is_info(self):
        self.handoff("wiki page `12345678901`.")
        result = self.facts()
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertIn("INFO [hashes]:", result.stdout)
        self.assertIn("12345678901 isn't a commit", result.stdout)

    # REQ-FACT-010
    def test_past_date(self):
        self.handoff("finish by 2020-01-01.")
        self.assertFact("pastDates", "by 2020-01-01")

    # REQ-FACT-010
    def test_before_date_isnt_a_deadline(self):
        self.handoff("only items last changed before 2020-01-01.")
        self.assertNotIn("[pastDates]", self.facts().stdout)

    # REQ-FACT-011
    def test_waits_on_done(self):
        self.handoff("build it after beta.")
        self.assertFact("waitsOnDone", "waits on beta")

    # REQ-FACT-012
    def test_pointers(self):
        self.handoff("see `code:README.md#Usage`.")
        self.assertEqual(self.facts().returncode, 0, self.facts().stdout)
        self.edit("workstreams/alpha/README.md", "#Usage", "#Install")
        self.assertFact("pointers", "no heading 'Install'")
        self.edit("workstreams/alpha/README.md", "`code:README.md#Install`", "`code:docs/x.md`")
        self.assertFact("pointers", "no such file")

    # REQ-FACT-012
    def test_pointer_line_citations(self):
        self.handoff("see `code:README.md:3-5,9` and `code:.../deep/file.md:2`.")
        self.assertNotIn("[pointers]", self.facts().stdout)
        self.edit("workstreams/alpha/README.md", "`code:README.md:3-5,9`", "`code:docs/x.md:3`")
        self.assertFact("pointers", "no such file")

    # REQ-FACT-012
    def test_pointer_branch(self):
        self.code_git("checkout", "-q", "-b", "next")
        (self.clone / "NEXT.md").write_text("# next\n")
        self.code_git("add", "NEXT.md")
        self.code_git("commit", "-qm", "next")
        self.code_git("push", "-q", "-u", "origin", "next")
        self.handoff("see `code:NEXT.md`.")
        self.assertFact("pointers", "no such file on code's main")
        self.write("pm.conf", (self.root / "pm.conf").read_text() + "\tpointerBranch = next\n")
        self.assertNotIn("[pointers]", self.facts().stdout)

    # REQ-FACT-004
    def test_remote_only_branch(self):
        self.code_git("worktree", "remove", str(self.worktree))
        self.code_git("branch", "-q", "-D", "alpha-build")
        result = self.facts()
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertIn("only on the remote here", result.stdout)
        self.code_git("push", "-q", "origin", "--delete", "alpha-build")
        self.code_git("fetch", "-q", "--prune")
        self.assertFact("worktrees", "no such branch")

    # REQ-FACT-001
    def test_reference_dir(self):
        self.write("inventory/hosts.md", "# Hosts\n\nLease runs until 2020-01-01.\n")
        self.assertNotIn("[pastDates]", self.facts().stdout)
        self.write("pm.conf", (self.root / "pm.conf").read_text().replace("[meta]\n", "[meta]\n\treference = inventory\n"))
        self.assertFact("pastDates", "inventory/hosts.md:3: past date")

    # REQ-FACT-001
    def test_reference_dir_skips_ignored_files(self):
        self.write("pm.conf", (self.root / "pm.conf").read_text().replace("[meta]\n", "[meta]\n\treference = inventory\n"))
        self.write(".gitignore", "inventory/raw/\n")
        self.write("inventory/raw/dump.md", "Lease runs until 2020-01-01.\n")
        self.assertNotIn("[pastDates]", self.facts().stdout)

    # REQ-FACT-001
    def test_history_is_not_current(self):
        self.write("DECISIONS.md", "# Decisions\n\n## Index\n\n## Decisions\n\nRan until 2020-01-01, then `deadbee`.\n")
        self.edit("workstreams/alpha/README.md", "## Tasks\n", "## Tasks\n\n- [x] Done by 2020-01-01 in `deadbee`.\n")
        result = self.facts()
        self.assertNotIn("[pastDates]", result.stdout)
        self.assertNotIn("[hashes]", result.stdout)

    # REQ-FACT-002
    def test_no_clone_is_skipped(self):
        shutil.rmtree(self.clone)
        result = self.facts()
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertIn("no clone of code", result.stdout)

    # REQ-FACT-002, REQ-CONF-005
    def test_no_path_is_no_clone(self):
        self.write("pm.local.conf", "")
        result = self.facts()
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertIn("no clone of code on this machine (repo.code.path", result.stdout)

    # REQ-CONF-005
    def test_dotted_repo_name_and_path(self):
        dotted = self.clone.parent / "code.v2.d"
        self.clone.rename(dotted)
        self.code_git("worktree", "repair", cwd=dotted)
        self.edit("pm.conf", '[repo "code"]', '[repo "co.de"]')
        self.edit("workstreams/alpha/README.md", "| code | alpha-build", "| co.de | alpha-build")
        self.write("pm.local.conf", f'[repo "co.de"]\n\tpath = {dotted}\n')
        result = self.facts()
        self.assertNotIn("no clone of", result.stdout)
        self.assertNotIn("[worktrees]", result.stdout)

    # REQ-FACT-003
    def test_worktree_anywhere(self):
        moved = self.clone.parent / "elsewhere" / "alpha"
        moved.parent.mkdir()
        self.code_git("worktree", "move", str(self.worktree), str(moved))
        result = self.facts()
        self.assertNotIn("[worktrees]", result.stdout)

    # REQ-CTX-004
    def test_dirty_branch(self):
        self.commit_local()
        self.assertEqual(pm("dirty", cwd=self.root).stdout, "")
        (self.worktree / "x").write_text("x")
        self.code_git("add", "x", cwd=self.worktree)
        self.assertIn("uncommitted changes in code alpha-build", pm("dirty", cwd=self.root).stdout)
        self.code_git("commit", "-qm", "x", cwd=self.worktree)
        self.assertIn("1 commit(s) on code alpha-build not pushed", pm("dirty", cwd=self.root).stdout)

    def commit_local(self):
        # pm.local.conf is the machine's own: ignore it, as pm init's .gitignore does.
        self.write(".gitignore", "pm.local.conf\n")
        subprocess.run(GIT + ["add", ".gitignore"], cwd=self.root, check=True)
        self.commit()


class LockTest(ProjectTest):
    def lock(self, command, session, var="PM_SESSION"):
        env = {k: v for k, v in os.environ.items() if k not in ("PM_SESSION", "CLAUDE_CODE_SESSION_ID")}
        env[var] = session
        return subprocess.run([sys.executable, str(PM), command], cwd=self.root,
                              capture_output=True, text=True, env=env)

    # REQ-LOCK-002
    def test_tool_session_without_pm_session(self):
        self.assertEqual(self.lock("lock", "s1", var="CLAUDE_CODE_SESSION_ID").returncode, 0)
        self.assertEqual((self.root / ".gitlock").read_text(), "s1\n")
        self.assertEqual(self.lock("unlock", "s1").returncode, 0)

    # REQ-LOCK-001
    def test_lock_and_unlock(self):
        self.assertEqual(self.lock("lock", "s1").returncode, 0)
        self.assertEqual((self.root / ".gitlock").read_text(), "s1\n")
        self.assertEqual(self.lock("lock", "s1").returncode, 0)
        self.assertEqual(self.lock("unlock", "s1").returncode, 0)
        self.assertFalse((self.root / ".gitlock").exists())

    # REQ-LOCK-001
    def test_another_holder(self):
        self.lock("lock", "s1")
        self.assertEqual(self.lock("lock", "s2").returncode, 1)
        result = self.lock("unlock", "s2")
        self.assertEqual(result.returncode, 1)
        self.assertIn("never remove another's lock", result.stderr)
        self.assertEqual((self.root / ".gitlock").read_text(), "s1\n")

    def status(self, cwd=None):
        return subprocess.run(GIT + ["status", "--porcelain"], cwd=cwd or self.root,
                              capture_output=True, text=True, check=True).stdout

    # REQ-LOCK-005
    def test_lock_excluded(self):
        exclude = self.root / ".git" / "info" / "exclude"
        exclude.write_text("# no newline at the end", encoding="utf-8")
        self.lock("lock", "s1")
        self.lock("unlock", "s1")
        self.lock("lock", "s1")
        self.assertEqual(exclude.read_text().splitlines(), ["# no newline at the end", ".gitlock"])
        self.assertEqual(self.status(), "")

    # REQ-LOCK-005
    def test_lock_excluded_from_worktree(self):
        worktree = self.root.parent / "worktree"
        subprocess.run(GIT + ["worktree", "add", "-q", "-b", "side", str(worktree)], cwd=self.root, check=True)
        env = {**os.environ, "PM_SESSION": "s1"}
        result = subprocess.run([sys.executable, str(PM), "lock", str(worktree)], cwd=self.root,
                                capture_output=True, text=True, env=env)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(".gitlock", (self.root / ".git" / "info" / "exclude").read_text().splitlines())
        self.assertEqual(self.status(worktree), "")

    # REQ-LOCK-005
    def test_ignored_lock_not_excluded(self):
        self.write(".gitignore", ".gitlock\n")
        subprocess.run(GIT + ["add", ".gitignore"], cwd=self.root, check=True)
        self.commit()
        exclude = self.root / ".git" / "info" / "exclude"
        before = exclude.read_text() if exclude.exists() else None
        self.lock("lock", "s1")
        self.assertEqual(exclude.read_text() if exclude.exists() else None, before)
        self.assertEqual(self.status(), "")


def plugin_copy(dest, version):
    """A copy of the plugin at `dest` whose plugin.json says `version`; returns its pm."""
    for d in ("scripts", "rules", "templates", "adapters"):
        shutil.copytree(REPO / d, dest / d)
    (dest / ".claude-plugin").mkdir()
    (dest / ".claude-plugin" / "plugin.json").write_text(json.dumps({"name": "pm", "version": version}))
    return dest / "scripts" / "pm"


class VersionTest(ProjectTest):
    """The fixture project, checked by a plugin copy with a chosen installed version."""

    def run(self, result=None):
        with tempfile.TemporaryDirectory() as tmp:
            self.plugins = Path(tmp)
            return super().run(result)

    def pm(self, installed, *args):
        dest = self.plugins / installed
        pm_path = dest / "scripts" / "pm" if dest.exists() else plugin_copy(dest, installed)
        return subprocess.run([sys.executable, str(pm_path), *args], cwd=self.root, capture_output=True, text=True)

    def record(self, version):
        if version is None:
            subprocess.run(["git", "config", "-f", "pm.conf", "--unset", "plugin.version"], cwd=self.root)
        else:
            subprocess.run(["git", "config", "-f", "pm.conf", "plugin.version", version], cwd=self.root, check=True)
        subprocess.run(GIT + ["commit", "-qam", "record", "--allow-empty"], cwd=self.root, check=True)

    def gap(self, recorded, installed):
        self.record(recorded)
        result = self.pm(installed, "version")
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout

    # REQ-UPG-002
    def test_gaps(self):
        cases = [
            ("0.1", "0.1.0", "none"),
            ("0.1", "0.1.7", "none"),  # patches need no project change
            ("0.1", "0.2.0", "major"),  # below 1.0, a minor release may break
            ("0.3", "1.0.0", "major"),
            ("1.2", "1.3.0", "minor"),
            ("1.2", "1.2.9", "none"),
            ("1.2", "2.0.0", "major"),
            ("1.10", "1.9.0", "minor"),  # compared as numbers, not text
            ("2.0", "1.4.0", "major"),
        ]
        for recorded, installed, gap in cases:
            with self.subTest(recorded=recorded, installed=installed):
                self.assertIn(f"gap: {gap}", self.gap(recorded, installed))

    # REQ-CONF-008
    def test_unset_counts_as_first_release(self):
        out = self.gap(None, "0.1.3")
        self.assertIn("recorded: 0.1\n", out)
        self.assertIn("gap: none", out)
        self.assertIn("gap: major", self.gap(None, "0.2.0"))

    # REQ-CONF-008
    def test_malformed(self):
        for value in ("1", "1.2.3", "v1.2", "latest"):
            with self.subTest(value=value):
                self.record(value)
                result = self.pm("1.2.0", "check")
                self.assertEqual(result.returncode, 1)
                self.assertIn(f"plugin.version must be <major>.<minor>, like 0.1, not '{value}'", result.stderr)
                self.assertNotIn("Traceback", result.stderr)
                context = self.pm("1.2.0", "context", "--no-fetch")
                self.assertEqual(context.returncode, 0, context.stderr)
                self.assertIn("# pm core rules", context.stdout)
                self.assertIn("plugin.version must be", context.stdout)

    # REQ-UPG-001
    def test_unreadable_installed_version(self):
        for version in ("v1.2.0", "1", None):
            with self.subTest(version=version):
                pm_path = plugin_copy(self.plugins / str(version), "0.0.0")
                manifest = pm_path.parent.parent / ".claude-plugin" / "plugin.json"
                manifest.write_text(json.dumps({"name": "pm"} if version is None else {"name": "pm", "version": version}))
                run = lambda *a: subprocess.run([sys.executable, str(pm_path), *a], cwd=self.root,
                                                capture_output=True, text=True)
                check = run("check")
                self.assertEqual(check.returncode, 1)
                self.assertIn("plugin.json", check.stderr)
                self.assertNotIn("Traceback", check.stderr)
                context = run("context", "--no-fetch")
                self.assertEqual(context.returncode, 0, context.stderr)
                self.assertIn("# pm core rules", context.stdout)
                self.assertIn("plugin.json", context.stdout)

    # REQ-UPG-001
    def test_installed_through_a_symlink(self):
        pm_path = plugin_copy(self.plugins / "real", "3.4.5")
        link = self.plugins / "bin" / "pm"
        link.parent.mkdir()
        link.symlink_to(pm_path)
        result = subprocess.run([sys.executable, str(link), "version"], cwd=self.root, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("installed: 3.4.5", result.stdout)

    # REQ-UPG-003
    def test_ahead(self):
        self.assertIn("gap: minor (update the plugin)", self.gap("1.3", "1.2.0"))
        self.assertIn("gap: major (update the plugin)", self.gap("2.0", "1.2.0"))
        result = self.pm("1.2.0", "check")
        self.assertIn("ISSUE [pluginVersion]: this project was brought up to pm 2.0, newer than the installed pm 1.2", result.stdout)
        self.assertIn("update the plugin", result.stdout)
        self.assertNotIn("/pm:upgrade", result.stdout)
        self.assertIn("update the plugin", self.pm("1.2.0", "context", "--no-fetch").stdout)

    # REQ-UPG-004
    def test_context(self):
        self.record("1.2")
        self.assertNotIn("Plugin version", self.pm("1.2.5", "context", "--no-fetch").stdout)
        minor = self.pm("1.3.0", "context", "--no-fetch").stdout
        self.assertIn("a minor gap. At the next natural break, suggest the user run `/pm:upgrade`", minor)
        major = self.pm("2.0.0", "context", "--no-fetch").stdout
        self.assertIn("a major gap. Make no changes to the project meta until it's closed, except through `/pm:upgrade`", major)
        self.assertIn("run `/pm:upgrade`", major)

    # REQ-UPG-005
    def test_check(self):
        self.record("1.2")
        result = self.pm("1.2.1", "check")
        self.assertEqual((result.returncode, result.stdout.strip()), (0, "check: OK"))
        result = self.pm("1.3.0", "check")
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertIn("INFO [pluginVersion]: this project was brought up to pm 1.2, but pm 1.3 is installed (a minor gap)", result.stdout)
        result = self.pm("2.0.0", "check")
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertIn("ISSUE [pluginVersion]:", result.stdout)
        self.assertIn("run `/pm:upgrade`", result.stdout)
        self.write("pm.local.conf", '[check "pluginVersion"]\n\tlevel = off\n')
        result = self.pm("2.0.0", "check")
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertNotIn("pluginVersion", result.stdout)

    # REQ-UPG-006
    def test_record(self):
        self.record("1.2")
        before = (self.root / "pm.conf").read_text()
        result = self.pm("2.1.3", "version", "--record")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), "recorded: 2.1")
        self.assertEqual((self.root / "pm.conf").read_text(), before.replace("version = 1.2", "version = 2.1"))
        self.assertIn("gap: none", self.pm("2.1.3", "version").stdout)

    # REQ-UPG-006
    def test_record_refuses_when_ahead(self):
        self.record("2.0")
        before = (self.root / "pm.conf").read_text()
        result = self.pm("1.9.0", "version", "--record")
        self.assertEqual(result.returncode, 1)
        self.assertIn("update the plugin instead", result.stderr)
        self.assertEqual((self.root / "pm.conf").read_text(), before)

    # REQ-INIT-008
    def test_init_records_installed(self):
        dest = self.plugins / "new-project"
        result = self.pm("2.7.1", "init", str(dest))
        self.assertEqual(result.returncode, 0, result.stderr)
        version = subprocess.run(["git", "config", "-f", str(dest / "pm.conf"), "plugin.version"],
                                 capture_output=True, text=True).stdout.strip()
        self.assertEqual(version, "2.7")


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

    # REQ-DEV-001
    def test_checkout(self):
        plugin = self.tmp / "agentic-project-manager"
        self.assertTrue(self.dev(plugin, git_root=plugin).startswith("development:"))

    # REQ-DEV-001
    def test_not_a_checkout(self):
        self.assertTrue(self.dev(self.tmp / "pm").startswith("release:"))

    # REQ-DEV-001
    def test_plugin_cache(self):
        plugin = self.tmp / "plugins" / "cache" / "market" / "pm" / "0.1.0"
        self.assertTrue(self.dev(plugin, git_root=plugin).startswith("release:"))

    # REQ-DEV-001
    def test_subdirectory_of_a_checkout(self):
        plugin = self.tmp / "monorepo" / "pm"
        plugin.mkdir(parents=True)
        self.assertTrue(self.dev(plugin, git_root=plugin.parent).startswith("unsure:"))

    # REQ-DEV-002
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
