---
name: workstream
description: Start, checkpoint, hand off or close work on one workstream of a pm project - check the project meta's files, load only that workstream's context, report and wait for a go-ahead, keep its README and the STATUS.md row current while working, and leave a snapshot at the end. Use at the start of any session working on a workstream (/pm:workstream <name>), when the user says "wrap up", "checkpoint" or "handoff" in one, when creating a new workstream, or when one is finished and should be closed.
---

# project

Usage: `/pm:workstream <name>`, or `/pm:workstream <name>: <instructions>` to start on given work.
Run from the project meta's root (the directory with `pm.conf`); paths below are relative to it.
The CLI is `${CLAUDE_PLUGIN_ROOT}/scripts/pm` (`pm` below).
Read `.pm/overlays/workstream.md` first if it exists: the project's additions win over this file.

## Start

1. `pm sync` (if it can't fast-forward, stop and ask), then `pm check`.
   Fix mechanical issues right away (a status mismatch, a missing section, a link to a renamed file) and commit them as `project: fix <what>`; if the right fix is ambiguous, ask.
   Other sessions or people may share this checkout: leave their uncommitted changes alone, and commit only your own paths.
2. Resolve `<name>` against the directories in `workstreams/`: a prefix, a substring, a typo, or a topic is enough.
   One clear match: say which and go on.
   Several or none: ask the user, offering the best matches (active ones in `STATUS.md` first); no name given: offer the in-progress ones.
3. Read `STATUS.md` and `workstreams/<name>/README.md`; read other files only when the task needs them.
   For each repo the workstream touches, read its own `AGENTS.md` or the tool's instructions file, since sessions start in the project meta and don't load them.
   New workstream:
   1. Copy `.pm/templates/workstream/README.md` if it exists, else `${CLAUDE_PLUGIN_ROOT}/templates/workstream/README.md`, to `workstreams/<name>/README.md`.
   2. Replace every `<...>` placeholder.
   3. Add its `STATUS.md` row (an `idea` goes in "Ideas").
   4. Confirm the scope with the user.
4. Report in at most 5 lines: the status, the handoff snapshot and its age (the README's last commit, `git log -1 --format=%cs -- <README>`), and the proposed next step.
   **Wait for the go-ahead** (core rules, "Pacing"), unless the user gave instructions with the command: those are the go-ahead for that work, so start on it after the report; anything beyond them still waits.

## While working

- Delegate mechanical collection and distillation to a cheap model, design and decisions to a strong one; check a distillation's values against the raw source before presenting them.
- At each completed task, tick it in the README (one line; the details stay in git) and commit.
- Record decisions as they're made, each with its reason: local ones in the README's `## Decisions`, cross-cutting ones in `DECISIONS.md` (a `###` entry under its short name, its `**Last changed:**` date under that, plus an index line).
  A decision that changes is edited in place.
- Code goes on a branch in a worktree, beside the clone unless `AGENTS.md` or the user's instructions say otherwise; work there by absolute path.
  A worktree inside the project meta must be gitignored there.
  Each branch gets a row in the README's `## Branches` table when it's created (state `open`, rows in landing order); set it to `merged` or `dropped` when it lands or is abandoned.
- External docs (`features.externalDocs` in `pm.conf`): never edit them from here; list proposed changes under the README's `## Doc updates` (add the section if missing) for the coordinator.

## Checkpoint

On "wrap up", a finished milestone, or a long context; the `handoff` skill runs these steps before a compaction.

1. `pm sync`, so two people's checkpoints don't conflict.
2. Update the README: tasks, decisions, doc updates, and `## Handoff notes`.
   **Rewrite** the handoff as a snapshot (state, next, waiting on, gotchas; about 10 lines; branches live in the `## Branches` table); don't append a dated block.
   Rewriting replaces all of it: carry over what still holds (access paths, keys' fingerprints, gotchas), or move lasting facts into Decisions, Tasks or a topic file first.
3. Update the `STATUS.md` row (one line of state plus the next step) and "Waiting on" (`- <name>: <handle>: <what>`, matching the README's `**Waiting on:**` line); set "Last updated" to today.
   Small items with no workstream home go in `TODO.md`; delete finished ones there.
4. Promote anything the session saved to the tool's memory into the project meta (`AGENTS.md`, an overlay, the README), then delete the memory.
5. Run `pm check --facts` until it prints `check: OK`: it also compares the Branches table, cited hashes, dates and `repo:path` pointers with the repos on this machine.
6. Commit in atomic groups (one workstream's update per commit), and push as `meta.push` allows.
7. Self-improve: if this skill or `pm check` proved wrong, missing or a source of friction this session, or the user corrected how the work was done, fix it as the core rules say ("Skills improve themselves").

## Closing

A finished workstream is compacted, not deleted: other files and code comments link into it, and git holds its history.

1. Find links into it (`grep -rn 'workstreams/<name>/'` in the project meta and the repos it touched).
2. Move each open item to its new home (another README, `TODO.md`), and each lasting gotcha or runbook into the code repo's docs, beside the code.
3. Rewrite the README as a closure record: `**Status:** done (closed <date>)`, `## Outcome` (what exists, where its config and runbooks live), `## Decisions` (one line each, with the reason), `## Where the leftovers went`, `## Handoff notes` ("Closed; nothing in progress"), and `## Doc updates` if any are pending.
4. Keep topic files that are linked or still useful; delete finished raw work.
5. Set every `## Branches` row to `merged` or `dropped`; make the `STATUS.md` row one line; run `pm check --facts`.
6. Tag the closing commit `milestone/<name>` with a two- or three-line summary of what exists now; tags stay local unless the project's `AGENTS.md` says to push them.
