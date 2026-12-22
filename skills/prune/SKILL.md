---
name: prune
description: Hygiene pass over a pm project's project meta's files - run pm check and fix what it flags, collapse handoffs that grew back into logs, trim STATUS rows and TODO.md, promote the tool's memory and open lessons, and report stale waiting items, branches and pending doc updates. Use when the user says "prune", "tidy the project files", "hygiene pass" or "clean up STATUS/TODO", when pm check flags issues a project session can't fix in its own scope, about weekly, or when the user types /pm:prune.
---

# prune

Usage: `/pm:prune` (the whole project) or `/pm:prune <workstream>`.
Run from the project meta's root, as the coordinator; the CLI is `${CLAUDE_PLUGIN_ROOT}/scripts/pm` (`pm` below).
Read `.pm/overlays/prune.md` first if it exists: the project's additions win over this file.
It edits the project meta only, never code repos or external docs.

## Rule

Never drop a lasting fact: a still-true gotcha, a design reason, a measurement a decision depends on, a standing rule, an open task or an open question.
Move it (to Decisions, Tasks, or a topic file beside the README) before deleting the history around it.

## Steps

1. `pm sync`, then `pm check --facts`; save its output.
2. **Memory and lessons.** Promote what the session's tool saved to memory for this project into the project meta (`AGENTS.md`, an overlay, a README), then delete it.
   Open entries in `.pm/lessons.md`: project-specific ones become overlay edits; generic ones stay for the maintainer (or go upstream in development mode).
3. **Fix what `pm check` flags:**
   - Long handoff: rewrite it as the template's snapshot, moving lasting facts first.
   - Long `STATUS.md` row: one line of state plus the next step; details go to the README.
   - `TODO.md`: delete done items; move a workstream's work to its README; give long items one line and a link.
   - Done tasks too long: collapse them into a few "Done (details in git)" lines grouped by theme, keeping what a later task still needs.
   - A `done` workstream not yet closed: close it as the `workstream` skill says.
   - A `--facts` issue (worktrees, remote branches, hashes, past dates, pointers, waits on done workstreams): fix the claim, or reword history so it doesn't read as current; a branch that landed gets `merged` in its Branches row.

   For a big README, delegate the rewrite to a cheap model with these rules, then have a second delegate diff it for lost facts and open tasks before committing.
4. **Look for what `pm check` can't see**, and fix or report:
   - a handoff's "Next" or a `STATUS.md` row that's already done, or that disagrees with the other;
   - dates in the past (targets, waiting items);
   - done tasks longer than one line, finished checklists or logs kept in Tasks;
   - `## Doc updates` items already applied in the external docs (check read-only): delete them, and list the real pending ones;
   - `idea` workstreams outside the "Ideas" table, or others inside it.
5. **Report only**, never change: code repos' branches no workstream claims (`unclaimed` notes), and stale rules in `AGENTS.md`.
6. Rerun `pm check --facts` until `check: OK`.
   Commit one area per commit (`prune: memory`, `<workstream>: snapshot handoff`) and push as `meta.push` allows.
7. Report in a few lines: sizes before and after (`STATUS.md`, `TODO.md`, the largest READMEs), what moved where, what waits on whom.

## Self-improve

A problem that recurs across passes becomes a check in `pm check` (core rules, "Skills improve themselves"), not another step here.
