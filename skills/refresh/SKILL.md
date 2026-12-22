---
name: refresh
description: Catch a long-running pm session up on rules and project meta that changed since it started - fast-forward the project meta, list what changed (AGENTS.md, pm.conf, DECISIONS.md, overlays, STATUS.md, workstream READMEs), reread what the session depends on, and report what's different for it. Use when the user says the project meta or rules changed, asks a session to "refresh", "catch up", "reload the rules" or "pull the latest meta", or types /pm:refresh [since].
---

# refresh

Usage: `/pm:refresh` or `/pm:refresh <commit|date>`.
Run from the project meta's root.
Read `.pm/overlays/refresh.md` first if it exists: the project's additions (for example, config outside the project meta that sessions depend on) win over this file.
Read-only apart from a fast-forward; it never edits, commits or rewrites anything.

## Steps

1. **Baseline:** the oldest state this session already knows.
   - An argument from the user wins (a commit, or a date git understands).
   - Otherwise the session's start state, if it's still in context.
   - Otherwise the session's start date, or one day ago.

   For a date, the baseline commit is `git rev-list -1 --before=<date> HEAD`.
2. **Sync:** `git fetch -q`, then `git merge --ff-only @{upstream}` only if the branch is behind with no local commits.
   If it can't fast-forward, stop and ask.
   Others' uncommitted changes in `git status --short`: leave them alone.
3. **What changed:** `git log --format='%h %ad %an: %s' --date=short <base>..HEAD` and `git diff --stat <base> HEAD`; full diffs of the rules files: `git diff <base> HEAD -- AGENTS.md pm.conf DECISIONS.md .pm/overlays/`.
4. **Reread** whole files, not diffs, of what the session depends on: always `AGENTS.md` and `STATUS.md`; its workstream README, if it has one; any changed file it has read or works from.
   Changes outside the session's area: the diff and the commit subjects are enough.
5. **Report** in about 10 lines:
   - rules that changed, and what the session will now do differently;
   - changes to its own workstream (status, decisions, handoff, tasks written by others);
   - anything already done under the old rules that now conflicts: say so, and don't fix it without a go-ahead;
   - or, if nothing relevant changed, one line saying so.

A refresh that misses something every session depends on (a new file, a config outside the project meta) is a lesson: add it to the overlay, or to this skill as the core rules say.
