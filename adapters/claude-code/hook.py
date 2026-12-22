#!/usr/bin/env python3
"""Claude Code hooks for pm: `hook.py <session-start|pre-compact|pre-tool-use>`.

Reads the hook's JSON input on stdin; see hooks.json for the events.
Python 3.9+ standard library only, like scripts/pm.
"""

import json
import os
import re
import shlex
import subprocess
import sys
import tempfile
from pathlib import Path

PLUGIN_ROOT = Path(__file__).resolve().parent.parent.parent
PM = [sys.executable, str(PLUGIN_ROOT / "scripts" / "pm")]
LOCK = ".gitlock"

# git subcommands that write the repo (refs, index, worktree); reads and fetch
# are fine during another session's rebase.
GIT_WRITES = {
    "add", "am", "apply", "branch", "checkout", "cherry-pick", "clean", "commit", "gc", "merge",
    "mv", "notes", "pull", "push", "rebase", "reset", "restore", "revert", "rm", "stash",
    "switch", "tag", "update-ref", "worktree",
}
# `git branch`, `git tag`, `git stash` and `git worktree` only read with these.
READ_ONLY_ARGS = {"-l", "--list", "-a", "--all", "-r", "--remotes", "-v", "-vv", "--show-current",
                  "--contains", "--merged", "--no-merged", "list", "show"}


def pm_root(cwd):
    for p in (Path(cwd), *Path(cwd).parents):
        if (p / "pm.conf").is_file():
            return p
    return None


def switch_allowed(root):
    """`worktrees.switch` from pm.local.conf, else pm.conf; off unless set true."""
    for name in ("pm.local.conf", "pm.conf"):
        f = root / name
        if f.is_file():
            out = subprocess.run(["git", "config", "-f", str(f), "--type", "bool", "worktrees.switch"],
                                 capture_output=True, text=True)
            if out.returncode == 0:
                return out.stdout.strip() == "true"
    return False


def emit(event, **fields):
    print(json.dumps({"hookSpecificOutput": {"hookEventName": event, **fields}}))


def session_start(data):
    root = pm_root(data.get("cwd", "."))
    if root is None:
        return 0  # silent outside pm projects
    env_file = os.environ.get("CLAUDE_ENV_FILE")
    if env_file and data.get("session_id"):
        # Lets `pm lock` name this session as a lock's holder: Bash commands
        # don't otherwise see the session id.
        with open(env_file, "a", encoding="utf-8") as f:
            f.write(f"export PM_SESSION={shlex.quote(data['session_id'])}\n")
    out = subprocess.run(PM + ["context", str(root), "--adapter", "claude-code"],
                         capture_output=True, text=True)
    if out.returncode == 0:
        emit("SessionStart", additionalContext=out.stdout)
    return 0


def marker(session_id):
    base = os.environ.get("CLAUDE_PLUGIN_DATA") or tempfile.gettempdir()
    return Path(base) / f"pm-compact-blocked-{re.sub(r'[^A-Za-z0-9_-]', '-', session_id)}"


def pre_compact(data):
    root = pm_root(data.get("cwd", "."))
    if root is None:
        return 0
    dirty = subprocess.run(PM + ["dirty", str(root)], capture_output=True, text=True)
    if data.get("trigger") == "auto":
        # Never block an automatic compaction: a full context could wedge the
        # session. Steer the summary instead (stdout becomes its instructions).
        print("Keep: which pm workstream this session works on, its handoff state and next step, "
              "go-aheads given and questions still open, and any unrecorded work:\n" + dirty.stdout)
        return 0
    flag = marker(data.get("session_id", "unknown"))
    if dirty.returncode == 0 or flag.exists():
        flag.unlink(missing_ok=True)
        return 0
    flag.parent.mkdir(parents=True, exist_ok=True)
    flag.touch()
    print("pm: unrecorded work would only survive in the summary; run the handoff skill first, "
          "or /compact again to go ahead anyway.\n" + dirty.stdout, file=sys.stderr)
    return 2


def git_targets(command, cwd):
    """Directories of the git write commands in a shell command line, best effort."""
    lexer = shlex.shlex(command.replace("\n", " ; "), posix=True, punctuation_chars=True)
    lexer.whitespace_split = True
    try:
        tokens = list(lexer)
    except ValueError:
        return []
    segments, words = [], []
    for token in tokens:
        if token and all(c in "&|;()" for c in token):  # an operator ends a simple command
            segments.append(words)
            words = []
        else:
            words.append(token)
    segments.append(words)
    targets = []
    for words in segments:
        while words and re.match(r"\w+=", words[0]):  # VAR=value prefixes
            words.pop(0)
        if words[:1] == ["cd"] and len(words) > 1:
            cwd = os.path.join(cwd, os.path.expanduser(words[1]))
            continue
        if words[:1] != ["git"]:
            continue
        where, i = cwd, 1
        while i < len(words) and words[i].startswith("-"):
            if words[i] == "-C" and i + 1 < len(words):
                where = os.path.join(where, os.path.expanduser(words[i + 1]))
                i += 1
            elif words[i] == "-c":
                i += 1
            i += 1
        if i >= len(words) or words[i] not in GIT_WRITES:
            continue
        rest = words[i + 1:]
        if words[i] in {"branch", "tag", "stash", "worktree"} and (
            not rest or set(rest) & READ_ONLY_ARGS
        ):
            continue
        targets.append(where)
    return targets


def pre_tool_use(data):
    tool, cwd = data.get("tool_name"), data.get("cwd", ".")
    if tool == "EnterWorktree":
        root = pm_root(cwd)
        if root and not switch_allowed(root):
            emit("PreToolUse", permissionDecision="deny", permissionDecisionReason=(
                "pm: switching this session into a worktree blocks edits to the project meta, and this project "
                "doesn't allow it (worktrees.switch); work in the worktree by absolute path instead."))
        return 0
    if tool != "Bash":
        return 0
    me = os.environ.get("PM_SESSION") or data.get("session_id")
    for where in git_targets(data.get("tool_input", {}).get("command", ""), cwd):
        top = subprocess.run(["git", "rev-parse", "--show-toplevel"], cwd=where,
                             capture_output=True, text=True) if os.path.isdir(where) else None
        if not top or top.returncode != 0:
            continue
        lock = Path(top.stdout.strip()) / LOCK
        if lock.exists():
            holder = lock.read_text(encoding="utf-8").strip()
            if holder != data.get("session_id") and holder != me:
                emit("PreToolUse", permissionDecision="deny", permissionDecisionReason=(
                    f"pm: {lock} is held by {holder or 'someone'}: no git writes there until it's gone. "
                    f"Wait for it in the background (until [ ! -e {shlex.quote(str(lock))} ]; do sleep 10; done) "
                    "and do other work; never remove a lock you didn't create."))
                return 0
    return 0


def main():
    handlers = {"session-start": session_start, "pre-compact": pre_compact, "pre-tool-use": pre_tool_use}
    if len(sys.argv) != 2 or sys.argv[1] not in handlers:
        print(f"usage: hook.py <{'|'.join(handlers)}>", file=sys.stderr)
        return 1
    try:
        data = json.load(sys.stdin)
    except ValueError:
        return 0  # never break the session over bad input
    return handlers[sys.argv[1]](data)


if __name__ == "__main__":
    sys.exit(main())
