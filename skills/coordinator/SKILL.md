---
name: coordinator
description: Start or check in as a pm project's coordinator - the session mode that sees every workstream, keeps STATUS.md, TODO.md and DECISIONS.md current, tracks dated items and what waits on each person, applies pending external doc updates, and suggests what's next. Use when the user says "you're the coordinator", asks for an overall status report, next steps, upcoming deadlines or what's waiting on them across workstreams, or types /pm:coordinator.
---

# coordinator

Run from the project meta's root; the CLI is `${CLAUDE_PLUGIN_ROOT}/scripts/pm` (`pm` below).
Read `.pm/overlays/coordinator.md` first if it exists: the project's additions (for example, where external docs live and how they're edited) win over this file.

The coordinator owns the cross-cutting files (`STATUS.md`'s "Next" and "Waiting on", `TODO.md`, `DECISIONS.md`) and, when `features.externalDocs` is on, the external docs.
It doesn't do a workstream's work: that runs in its own session (`/pm:workstream <name>`).

## Start

1. `pm sync` (if it can't fast-forward, stop and ask), then `pm check --facts`; fix mechanical issues as the `workstream` skill describes.
2. Read `STATUS.md` and `TODO.md`.
   Read a workstream README only when its row, a dated item or a pending doc update calls for it.
3. Recent history since the last check-in (default: about 3 days): `git log --oneline --since=<date>` in the project meta; for each repo in `pm.conf`, fetch its clone (`repo.<name>.path` in `pm.local.conf`) and log its default branch, plus the commits of each `open` row in the workstreams' `## Branches` tables not yet on it.
   Flag work `STATUS.md` doesn't reflect yet, unpushed or long-unmerged branches, and pending `fixup!`/`squash!` commits.
4. Pending doc updates (external docs on): the `## Doc updates` sections of `workstreams/*/README.md`, skipping "None pending".
5. Dated items: search `workstreams/`, the reference directory (`reference/`, or `meta.reference`) and `TODO.md` for dates from today to about six weeks out.
   Drop past and settled ones; flag a date a newer note contradicts.
6. Open lessons in `.pm/lessons.md`, if any.
7. Report in about 25 lines:
   - one line per active workstream, with notable recent commits;
   - dated items, sorted by date;
   - what waits on each person (`local.me` first);
   - pending doc updates and open lessons;
   - 3–4 suggested next steps, in order (include `/pm:self-review` if `.pm/self-review-log.md`'s last entry is over two weeks old, or there is none).

   **Wait for the go-ahead.**

## While working

- External docs: apply pending updates as the overlay describes, then mark them applied in the workstream README ("None pending"); keep the docs current as changes land, pointing at the project meta or the code rather than copying volatile details.
- Record cross-cutting decisions in `DECISIONS.md` (by short name, edited in place), new dates or priorities in `STATUS.md`; commit and push as `meta.push` allows.
- Work for a workstream comes up: note it in that README's tasks and suggest `/pm:workstream <name>`.
- Lessons: when development mode is on (core rules, "Skills improve themselves"), take open lessons upstream; otherwise list them for the maintainer.

## Checkpoint

The coordinator has no README: its handoff is `STATUS.md`'s "Next" and "Waiting on", plus `TODO.md`.
Keep them current, run `pm check`, commit, push as allowed; before a compaction, use the `handoff` skill.
Then self-improve as the core rules say.
