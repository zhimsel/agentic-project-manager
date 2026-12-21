# pm core rules

This session is in a project managed with `pm`: its meta (status, decisions, subproject READMEs, handoffs) lives in the meta repo, apart from the code.
These rules apply to every session in it; the project's own rules are in its `AGENTS.md`, and win where they conflict.

## Pacing

- No new milestone, subproject or larger task without a go-ahead from the person who asked for the work, or an owner (`pm.conf`, `role = owner`).
  Finish the current step, report, propose what's next, and wait.
- A correction applies to what it named; ask before extending it to other approved work.

## Sessions

- Start with the `project` skill (`/pm:project <name>`) for one subproject, or the `coordinator` skill for the project as a whole.
- Offer the `handoff` skill in one line at natural break points.
  Compact within one stream of work; clear the session at milestone boundaries, after a few compactions, or when switching to a task the current context doesn't help.
  Before a clear, the old session runs the `refresh` skill (so its handoff follows the current rules), then the `handoff` skill.
- If a fresh session has to ask what the old one knew, the checkpoint missed it: add that to the README.
- After changing the meta's rules or the plugin's skills, tell the user which running sessions should run the `refresh` skill.
- Inside the meta, "project" and "subproject" both mean one workstream with its own README under `projects/`, unless the whole project is meant.

## Files

- Files hold current state, git holds history: handoffs are rewritten snapshots, a `STATUS.md` row is one line of state plus the next step, a done task is one line.
- Cite names, branches, files and tags, not bare IDs or short hashes (rebases orphan hashes); a decision is cited by its short name.
- No requester or date notes in prose ("(Alex, 2026-12-13)"): git has who and when; state the reason instead.
  Remove old ones when that text is next edited.
- Where a rule goes: always-apply rules in `AGENTS.md`, one domain's procedure in a skill overlay (`.pm/overlays/<skill>.md`) or a subproject README, shared reference in `reference/` (or the directory `meta.reference` in `pm.conf` names).
- Bulky output (command dumps, listings) goes to gitignored `raw/` or to a delegated session; only distilled results enter the context or committed files.
- Pull the meta before a checkpoint, so two people's checkpoints of one subproject don't conflict.
- Push the meta only as `meta.push` in `pm.conf` allows; push a code repo's branch only as `pm push-policy <repo> <branch>` allows.

## Git

- Git lock: while a `.gitlock` file exists in a checkout's root (a clone or any worktree), don't run git writes there, and preferably don't read either.
  Wait for it with a background watcher and do other work meanwhile.
  People take locks too, for their own rebases.
  Take one (`${CLAUDE_PLUGIN_ROOT}/scripts/pm lock <checkout>`) before a rebase, a run of fast-forwards or several commits in a row, and release it (`pm unlock <checkout>`) when done, even on failure.
  Never remove a lock you didn't create; if one looks stale, ask the user.
- Never rewrite history (amend, rebase, reset, force-push) in any repo, the meta included, without the user's consent; correct earlier commits with `fixup!`/`amend!` commits.
  The project's `AGENTS.md` or the user's own instructions may allow more.
- Code work goes on branches in worktrees (beside the clone, unless `AGENTS.md` or the user's instructions say otherwise); record each in its subproject's `## Branches` table.
  A clone you find and use that `pm.local.conf` doesn't list gets its full path there (`repo.<name>.path`).
  Switch the session's own directory into one only where `worktrees.switch` in `pm.conf` is on, since it blocks edits to the meta; switch back before editing the meta or checkpointing.

## Skills improve themselves

Every pm skill reads `.pm/overlays/<skill>.md` first when it exists; the overlay wins where they conflict.
When a skill proves wrong or causes friction in a session (not for a hypothetical):

- **Project-specific lesson:** edit the overlay, and commit it in the meta.
- **Generic lesson, development mode** (`${CLAUDE_PLUGIN_ROOT}/scripts/pm dev` prints `development: <checkout>`): edit the skill in that checkout, and commit it separately on a branch.
  If it prints `unsure`, ask the user, and record the answer with `pm dev --record yes|no` so later sessions don't ask again.
- **Generic lesson otherwise:** append it to `.pm/lessons.md` (what happened, the proposed fix); a development-mode session or the maintainer takes it upstream.
