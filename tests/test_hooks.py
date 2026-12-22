"""Tests for the Claude Code adapter's hooks (adapters/claude-code/hook.py)."""

import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
HOOK = REPO / "adapters" / "claude-code" / "hook.py"
FIXTURES = REPO / "tests" / "fixtures"
# Tests run inside the pre-commit hook too, where git's repo variables point at this repo.
for _var in ("GIT_DIR", "GIT_INDEX_FILE", "GIT_WORK_TREE", "GIT_COMMON_DIR", "GIT_PREFIX"):
    os.environ.pop(_var, None)
GIT = ["git", "-c", "user.name=Test", "-c", "user.email=test@example.com", "-c", "commit.gpgsign=false"]

spec = importlib.util.spec_from_file_location("hook", HOOK)
hook = importlib.util.module_from_spec(spec)
spec.loader.exec_module(hook)


class HookTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.root = self.tmp / "project"
        shutil.copytree(FIXTURES / "good", self.root)
        for args in (["init", "-q"], ["add", "-A"], ["commit", "-q", "-m", "fixture"]):
            subprocess.run(GIT + args, cwd=self.root, check=True)
        self.code = self.tmp / "code"
        self.code.mkdir()
        subprocess.run(GIT + ["init", "-q"], cwd=self.code, check=True)
        self.env = {k: v for k, v in os.environ.items() if k != "PM_SESSION"}
        self.env["CLAUDE_PLUGIN_DATA"] = str(self.tmp / "data")

    def run_hook(self, event, **data):
        data.setdefault("session_id", "s1")
        data.setdefault("cwd", str(self.root))
        return subprocess.run([sys.executable, str(HOOK), event], input=json.dumps(data),
                              capture_output=True, text=True, env=self.env)

    def decision(self, result):
        self.assertEqual(result.returncode, 0, result.stderr)
        if not result.stdout.strip():
            return None
        return json.loads(result.stdout)["hookSpecificOutput"]["permissionDecision"]


class SessionStartTest(HookTest):
    # REQ-HOOK-002
    def test_injects_context_and_session(self):
        env_file = self.tmp / "env"
        self.env["CLAUDE_ENV_FILE"] = str(env_file)
        result = self.run_hook("session-start", source="startup")
        self.assertEqual(result.returncode, 0, result.stderr)
        out = json.loads(result.stdout)["hookSpecificOutput"]
        self.assertEqual(out["hookEventName"], "SessionStart")
        self.assertIn("# pm core rules", out["additionalContext"])
        self.assertIn("AskUserQuestion", out["additionalContext"])
        self.assertEqual(env_file.read_text(), "export PM_SESSION=s1\n")

    # REQ-HOOK-001
    def test_silent_outside_a_project(self):
        result = self.run_hook("session-start", cwd=str(self.code))
        self.assertEqual((result.returncode, result.stdout), (0, ""))


class PreCompactTest(HookTest):
    # REQ-HOOK-003
    def test_clean_goes_through(self):
        self.assertEqual(self.run_hook("pre-compact", trigger="manual").returncode, 0)

    # REQ-HOOK-003
    def test_dirty_blocks_once(self):
        (self.root / "TODO.md").write_text("# TODO\n\nunsaved\n")
        first = self.run_hook("pre-compact", trigger="manual")
        self.assertEqual(first.returncode, 2)
        self.assertIn("uncommitted", first.stderr)
        self.assertEqual(self.run_hook("pre-compact", trigger="manual").returncode, 0)
        self.assertEqual(self.run_hook("pre-compact", trigger="manual").returncode, 2)

    # REQ-HOOK-004
    def test_auto_never_blocks(self):
        (self.root / "TODO.md").write_text("# TODO\n\nunsaved\n")
        result = self.run_hook("pre-compact", trigger="auto")
        self.assertEqual(result.returncode, 0)
        self.assertIn("Keep:", result.stdout)
        self.assertIn("uncommitted", result.stdout)


class PreToolUseTest(HookTest):
    def bash(self, command, **data):
        return self.decision(self.run_hook("pre-tool-use", tool_name="Bash",
                                           tool_input={"command": command}, **data))

    def lock(self, holder):
        (self.code / ".gitlock").write_text(holder + "\n")

    # REQ-LOCK-003
    def test_denies_writes_under_another_lock(self):
        self.lock("s2")
        for command in (f"git -C {self.code} commit -m x", f"cd {self.code} && git rebase main",
                        f"git -C {self.code} -c core.x=y push", f"echo hi; git -C {self.code} branch new"):
            with self.subTest(command=command):
                self.assertEqual(self.bash(command), "deny")

    # REQ-LOCK-003
    def test_allows_reads(self):
        self.lock("s2")
        for command in (f"git -C {self.code} status", f"git -C {self.code} log", f"git -C {self.code} branch",
                        f"git -C {self.code} fetch", f"git -C {self.code} stash list"):
            with self.subTest(command=command):
                self.assertIsNone(self.bash(command))

    # REQ-LOCK-003
    def test_allows_the_holder(self):
        self.lock("s1")
        self.assertIsNone(self.bash(f"git -C {self.code} commit -m x"))

    # REQ-LOCK-003
    def test_no_lock(self):
        self.assertIsNone(self.bash(f"git -C {self.code} commit -m x"))

    # REQ-HOOK-005
    def test_enter_worktree_denied_in_a_project(self):
        self.assertEqual(self.decision(self.run_hook("pre-tool-use", tool_name="EnterWorktree")), "deny")
        self.assertIsNone(self.decision(self.run_hook("pre-tool-use", tool_name="EnterWorktree",
                                                      cwd=str(self.code))))

    # REQ-HOOK-005 REQ-RULE-006
    def test_enter_worktree_allowed_by_setting(self):
        conf = self.root / "pm.conf"
        conf.write_text(conf.read_text() + "[worktrees]\n\tswitch = true\n")
        self.assertIsNone(self.decision(self.run_hook("pre-tool-use", tool_name="EnterWorktree")))
        (self.root / "pm.local.conf").write_text("[worktrees]\n\tswitch = false\n")
        self.assertEqual(self.decision(self.run_hook("pre-tool-use", tool_name="EnterWorktree")), "deny")
        core = (REPO / "rules" / "core.md").read_text()
        self.assertIn("`worktrees.switch`", core)
        self.assertIn("switch back before editing the project meta", core)


class GitTargetsTest(unittest.TestCase):
    # REQ-LOCK-004
    def test_parsing(self):
        cases = {
            "git commit -m 'a; b'": ["/w"],
            "git -C sub push": ["/w/sub"],
            "cd /x && git merge y": ["/x"],
            "FOO=1 git reset --hard": ["/w"],
            "git log | head; git diff": [],
            "echo git commit": [],
        }
        for command, want in cases.items():
            with self.subTest(command=command):
                self.assertEqual(hook.git_targets(command, "/w"), want)


if __name__ == "__main__":
    unittest.main()
