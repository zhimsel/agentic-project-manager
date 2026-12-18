# Requirements

The design requirements every change to this plugin must meet.
[design.md](design.md) explains why; this file says what must hold, in a form tests can check.

## Conventions

- Each requirement is one line: `- **REQ-<AREA>-<NNN>** <short name>: <statement>`.
- Statements follow [EARS](https://en.wikipedia.org/wiki/Easy_Approach_to_Requirements_Syntax) templates (always: "`pm` MUST ..."; event: "When ..., ..."; state: "While ..., ..."; option: "Where ..., ..."; unwanted: "If ..., then ...") with [RFC 2119](https://www.rfc-editor.org/rfc/rfc2119) keywords: MUST, MUST NOT, SHOULD, MAY.
- IDs are permanent: never renumber or reuse one.
  A requirement that no longer applies stays, marked `(withdrawn: <reason>)` after its name, so old references still resolve.
  A new requirement takes the next free number in its area.
- A change to the design must also change this file in the same PR.
  A change to this file must also change the design in the same PR.
- Tests name the requirements they verify in a comment above the test (`# REQ-LOCK-001`).
  A requirement no unit test can verify (skill behaviour, judgment) ends with `Verified by review: <how>.`
  `tests/test_spec.py` fails on a requirement with neither, and on a test citing an ID that doesn't exist or is withdrawn.
- Cite a requirement with its name, not its ID alone: "REQ-LOCK-001 (exclusive lock)".

## Development (DEV)

Requirements for developing the plugin itself.

- **REQ-DEV-001** Detection: `pm dev` MUST say `development` for a writable checkout root, `release` for a plugin cache or non-checkout, and `unsure` otherwise.
- **REQ-DEV-002** Recorded answer: where the user's answer is recorded, `pm dev` MUST use it, keyed by the plugin's path, per machine.
- **REQ-DEV-003** One version: `plugin.json`'s version MUST equal the newest `CHANGELOG.md` entry, and `marketplace.json` MUST NOT carry a version.
- **REQ-DEV-004** Changelog rules: `CHANGELOG.md` entries MUST follow "Releases" in `CONTRIBUTING.md`, which the changelog's header comment points to.

## Platform (PLAT)

- **REQ-PLAT-001** Standard library only: `scripts/pm` and the adapter hooks MUST import only Python 3.9+ standard library modules, and MUST NOT run any program but `git` and Python itself.
- **REQ-PLAT-002** No `bin/`: the plugin MUST NOT have a top-level `bin/` directory (claude.ai and Cowork refuse plugins with one).
- **REQ-PLAT-003** Tool-neutral core: skills, rules and templates MUST NOT name tool-specific terms; the only exception is `${CLAUDE_PLUGIN_ROOT}`.
- **REQ-PLAT-004** Plugin paths resolve: every `${CLAUDE_PLUGIN_ROOT}/<path>` in skills, rules and templates MUST name a file in the plugin.
- **REQ-PLAT-005** Skill identity: each skill's `name` MUST match its directory and its description MUST name `/pm:<name>`; every `/pm:<name>` in core text MUST name a skill that exists.
- **REQ-PLAT-006** Attribution: the plugin MUST NOT set a commit identity or attribution; each committer's own config decides.

## Configuration (CONF)

- **REQ-CONF-001** Project root: when a command runs inside a project, `pm` MUST use the nearest `pm.conf` at or above its path.
- **REQ-CONF-002** Outside a project: if no `pm.conf` is found, then `pm check` MUST exit 2 and say so.
- **REQ-CONF-003** git-config format: `pm` MUST read `pm.conf` and `pm.local.conf` with `git config -f`; if one is malformed, then `pm` MUST stop with an error naming it.
- **REQ-CONF-004** Local overrides: values in `pm.local.conf` MUST override `pm.conf` key by key.
- **REQ-CONF-005** Local files ignored: `pm init` MUST gitignore `pm.local.conf`, `raw/` and `.gitlock`, adding to an existing `.gitignore` rather than replacing it.
- **REQ-CONF-006** No machine paths committed: files `pm init` creates for committing MUST NOT contain the machine's paths.

## Checks (CHK)

- **REQ-CHK-001** Levels: every check MUST take `level = error | info | off`, and only `error` findings MUST count toward exit 1; if a level is invalid, then `pm` MUST stop with an error.
- **REQ-CHK-002** Limits: a check with a limit MUST read it from `check.<name>.max`; if it isn't a number, then `pm` MUST stop with an error.
- **REQ-CHK-003** Clean result: when nothing is wrong, `pm check` MUST print only `check: OK` and exit 0.
- **REQ-CHK-004** Subproject README: each `projects/<name>/` MUST have a `README.md` with a `**Status:**` line that starts with a known status.
- **REQ-CHK-005** Sections: an open subproject's README MUST have Goal, Tasks and Handoff notes; a closed one MUST have Outcome, Decisions and Handoff notes.
- **REQ-CHK-006** Handoff size: handoff notes over `handoffLines.max` non-blank lines MUST be reported.
- **REQ-CHK-007** Dashboard rows: `STATUS.md` MUST have one row per subproject with a matching status and notes within `statusNotes.max`, and no row without a subproject.
- **REQ-CHK-008** Waiting on: a README's `**Waiting on:**` line and a `- <name>:` line in `STATUS.md`'s "Waiting on" MUST exist together or not at all.
- **REQ-CHK-009** Last updated: while `STATUS.md` has uncommitted edits, its `Last updated` MUST be today.
- **REQ-CHK-010** TODO hygiene: `TODO.md` MUST have no done items and no line over `todoLines.max`.
- **REQ-CHK-011** Links: relative Markdown links MUST resolve; links inside code MUST be ignored.
- **REQ-CHK-012** Done tasks: done tasks over `doneTasks.max` bytes in a README SHOULD be reported, at `info` level by default.
- **REQ-CHK-013** Branches table: each `## Branches` row MUST have the five columns, a repo from `pm.conf` and a state of `open`, `merged` or `dropped`.
- **REQ-CHK-014** Decisions index: `DECISIONS.md` entry names MUST be unique, and its index MUST list exactly the entries.
- **REQ-CHK-015** Bare IDs: where `check.bareIds.pattern` is set, an ID matching it MUST NOT be cited without its name in the files every session reads.
- **REQ-CHK-016** Read-only and offline: `pm check` without `--facts` MUST NOT change files or contact a remote.
- **REQ-CHK-017** Unrecorded work: `pm check` SHOULD report as info uncommitted changes and unpushed commits in the meta.

## Facts (FACT)

`pm check --facts`, for `open` rows of a `## Branches` table.

- **REQ-FACT-001** Branch and worktree: the branch MUST exist in the repo's clone, with a worktree at the configured path.
- **REQ-FACT-002** Remote-only branch: if the branch exists only on the remote, then `pm` MUST report it as info rather than as a missing worktree.
- **REQ-FACT-003** Pushed: the branch MUST be on the remote, with no unpushed commits.
- **REQ-FACT-004** Behind base: a branch more than `behindBase.max` commits behind its base MUST be reported.
- **REQ-FACT-005** Done subprojects: a `done` subproject MUST NOT have `open` branches.
- **REQ-FACT-006** Unclaimed branches: branches no subproject claims SHOULD be reported as info.
- **REQ-FACT-007** Hashes: commit hashes cited in current text MUST resolve in some repo on the machine.
- **REQ-FACT-008** Past dates: "until", "by", "due" and similar dates in current text MUST NOT be past.
- **REQ-FACT-009** Waits on done: current text MUST NOT wait on a `done` subproject.
- **REQ-FACT-010** Pointers: a `` `repo:path#heading` `` pointer MUST name a file, and heading, on the repo's `pointerBranch` (default: its default branch).
- **REQ-FACT-011** Current text: `pm` MUST treat as current `STATUS.md`, the reference directory (`meta.reference`, default `reference/`), and each README's Status and Depends lines, handoff notes and open tasks; it MUST NOT check done tasks and decisions as current.
- **REQ-FACT-012** No clone: if a repo has no clone on this machine, then `pm` MUST skip it and say so as info.

## Init (INIT)

- **REQ-INIT-001** Skeleton: `pm init` MUST create a project that passes `pm check`.
- **REQ-INIT-002** No overwrite: if `pm.conf` or any template file already exists, then `pm init` MUST refuse and change nothing.
- **REQ-INIT-003** Instructions file: `pm init` MUST create `AGENTS.md` and no tool-specific instructions file, and MUST NOT copy the core rules into the project.

## Adopt (ADOPT)

- **REQ-ADOPT-001** Read-only survey: `pm adopt --survey` MUST NOT change anything in the project, ignored files included.
- **REQ-ADOPT-002** Plan outside: until the user approves, the adopt plan MUST live in the user's state directory, outside the project.
- **REQ-ADOPT-003** Survey content: the survey MUST report git state, layout gaps, existing skills, numbered decisions, old-shape lines, and every check as it would run once adopted.
- **REQ-ADOPT-004** Keep existing: where `--keep-existing` is given, `pm init` MUST add only the missing files.
- **REQ-ADOPT-005** Approval: the adopt skill MUST NOT commit before the user approves the plan, and each step MUST wait on the user's OK. Verified by review: an adopt pilot.
- **REQ-ADOPT-006** Nothing lost: every rule and check of the old system MUST be kept, mapped, or listed as dropped. Verified by review: an adopt pilot's diff of old rules against the result.

## Session context (CTX)

- **REQ-CTX-001** Context: `pm context` MUST give the core rules, the adapter's glossary, who the session acts for, whether the meta is behind, and the count of open lessons.
- **REQ-CTX-002** Context cap: `pm context` output MUST NOT exceed 10,000 characters.
- **REQ-CTX-003** Sync: when the meta is behind and clean, `pm sync` MUST fast-forward it; if it has diverged, then `pm sync` MUST exit 1 without merging.
- **REQ-CTX-004** Unrecorded work: `pm dirty` MUST report uncommitted or unpushed meta, and `open` branches with uncommitted or unpushed work, and exit 1 if there is any.

## Hooks (HOOK)

- **REQ-HOOK-001** Silent outside: outside a pm project, the hooks MUST NOT output anything.
- **REQ-HOOK-002** Session start: when a session starts in a project, the hook MUST inject `pm context` and export the session id as `PM_SESSION`.
- **REQ-HOOK-003** Manual compact: when the user compacts with unrecorded work, the hook MUST block once, and let the next compact through.
- **REQ-HOOK-004** Automatic compact: the hook MUST NOT block an automatic compaction.
- **REQ-HOOK-005** Worktree switch: where `worktrees.switch` is off (the default), switching the session's directory into a worktree MUST be denied in a pm project; where it's on, the switch MUST be allowed, and the core rules MUST say to switch back before editing the meta.

## Git lock (LOCK)

- **REQ-LOCK-001** Exclusive lock: if another holder holds a checkout's `.gitlock`, then `pm lock` MUST fail and `pm unlock` MUST NOT remove it.
- **REQ-LOCK-002** Session holder: `pm lock` MUST name the session as holder, from `PM_SESSION` or the agent tool's session id, and fall back to `user@host` only outside a session.
- **REQ-LOCK-003** Write guard: while another session holds a checkout's lock, the hook MUST deny git writes there, and MUST allow reads and the holder's own writes.
- **REQ-LOCK-004** Command parsing: the write guard MUST find git writes behind `cd`, `-C`, environment prefixes and compound commands.

## Skills (SKILL)

- **REQ-SKILL-001** Overlays: every skill run inside an existing meta MUST read `.pm/overlays/<skill>.md` first.
- **REQ-SKILL-002** Lessons inbox: where the plugin isn't in development mode, a session SHOULD record a generic lesson in `.pm/lessons.md`, and `pm context` SHOULD count them.

## Core rules (RULE)

- **REQ-RULE-001** Core rules size: `rules/core.md` SHOULD stay under 5,000 bytes, since every session pays for it.
- **REQ-RULE-002** Decisions by name: decisions MUST be identified by their short names, not numbers.
- **REQ-RULE-003** Go-ahead: a session MUST NOT start a new milestone, subproject or larger task without a go-ahead from whoever asked for the work, or an owner. Verified by review: the core rules and skills say so.
- **REQ-RULE-004** Pull before checkpoint: the checkpoint routine MUST pull the meta before committing. Verified by review: the `project` skill's checkpoint steps.
