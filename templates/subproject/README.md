# <Subproject name>

**Status:** <idea | not started | planning | in progress | blocked | done>
**Depends on:** <links to other subprojects>
**Repos touched:** <repos>

## Goal

## Scope

In scope and out of scope.

## Requirements

What was asked for, terse.

## Open questions

## Decisions

`- YYYY-MM-DD: <decision> (<why>)`

## Tasks

Open tasks in full; done tasks one line each (details stay in git).

- [ ] ...

## Branches

One row per branch the subproject works on, in landing order; `pm check --facts` compares them with the repos.
State: `open`, `merged` or `dropped`.

| Repo | Branch | Base | Lands in | State |
| ---- | ------ | ---- | -------- | ----- |

## Handoff notes

A snapshot, rewritten at each checkpoint (not appended), about 10 lines (`pm check` flags more than 15):

- **State:** where things stand.
- **Next:** the next step.
- **Waiting on:** <handle>: decisions or actions, if any (omit the line otherwise).
- **Gotchas:** only what a fresh session would trip over.

No date on the snapshot: the README's last commit dates it.
Git keeps the history; lasting findings go in Decisions, Tasks, or a topic file beside this README.
