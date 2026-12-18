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
- Inside the meta, "project" and "subproject" both mean one workstream with its own README under `projects/`, unless the whole project is meant.

## Files

- Files hold current state, git holds history: handoffs are rewritten snapshots, a `STATUS.md` row is one line of state plus the next step, a done task is one line.
- Cite names, branches, files and tags, not bare IDs or short hashes (rebases orphan hashes); a decision is cited by its short name.
- No requester or date notes in prose ("(Alex, 2026-12-13)"): git has who and when; state the reason instead.
- Where a rule goes: always-apply rules in `AGENTS.md`, one domain's procedure in a skill overlay (`.pm/overlays/<skill>.md`) or a subproject README, shared reference in `reference/` (or the directory `meta.reference` in `pm.conf` names).
- Bulky output (command dumps, listings) goes to gitignored `raw/` or to a delegated session; only distilled results enter the context or committed files.
- Pull the meta before a checkpoint, so two people's checkpoints of one subproject don't conflict.
- Push the meta only as `meta.push` in `pm.conf` allows; push a code repo's default branch only as its `repo.<name>.push` allows.

## Git

- Git lock: while a `.gitlock` file exists in a checkout's root, don't run git writes there; wait for it to go.
  Take one (`${CLAUDE_PLUGIN_ROOT}/scripts/pm lock <checkout>`) before a rebase, a run of fast-forwards or several commits in a row, and release it (`pm unlock <checkout>`) when done, even on failure; never remove one you didn't create.
- Never rewrite history in a code repo unless asked; correct earlier commits with `fixup!`/`amend!` commits.
- Code work goes on branches in worktrees, at the path `pm.conf` sets (`worktrees.path`, or a repo's own `repo.<name>.worktrees`); record each in its subproject's `## Branches` table; don't switch the session's own directory into one: that blocks edits to the meta.

## Skills improve themselves

Every pm skill reads `.pm/overlays/<skill>.md` first when it exists; the overlay wins where they conflict.
When a skill proves wrong or causes friction in a session (not for a hypothetical):

- **Project-specific lesson:** edit the overlay, and commit it in the meta.
- **Generic lesson, development mode** (`${CLAUDE_PLUGIN_ROOT}/scripts/pm dev` prints `development: <checkout>`): edit the skill in that checkout, and commit it separately on a branch.
  If it prints `unsure`, ask the user, and record the answer with `pm dev --record yes|no` so later sessions don't ask again.
- **Generic lesson otherwise:** append it to `.pm/lessons.md` (what happened, the proposed fix); a development-mode session or the maintainer takes it upstream.
