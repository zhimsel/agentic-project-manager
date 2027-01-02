# Requirements

The design requirements every change to this plugin must meet.
[design.md](design.md) explains why; this file says what must hold, in a form tests can check.

## Conventions

- Each requirement is one line: `- **REQ-<AREA>-<NNN>** <short name>: <statement>`.
- Statements follow [EARS](https://en.wikipedia.org/wiki/Easy_Approach_to_Requirements_Syntax) templates, with [RFC 2119](https://www.rfc-editor.org/rfc/rfc2119) keywords (MUST, MUST NOT, SHOULD, MAY):
    - always: "`pm` MUST ...";
    - event: "When ..., ...";
    - state: "While ..., ...";
    - option: "Where ..., ...";
    - unwanted: "If ..., then ...".
- IDs are permanent: never renumber or reuse one.
  A requirement that no longer applies stays, marked `(withdrawn: <reason>)` after its name, so old references still resolve.
  A new requirement takes the next free number in its area.
- A change to the design must also change this file in the same PR.
  A change to this file must also change the design in the same PR.
- Tests name the requirements they verify in a comment above the test (`# REQ-LOCK-001`).
  A requirement no unit test can verify (skill behaviour, judgment) ends with `Verified by review: <how>.`
  `tests/test_spec.py` fails on a requirement with neither, and on a test citing an ID that doesn't exist or is withdrawn.
- Cite a requirement with its name, not its ID alone: "REQ-LOCK-001 (exclusive lock)".

## Platform and packaging (PLAT)

What the plugin may depend on and how its files fit together, so it installs and runs on any machine and under any agent tool, leaving identity to each user's git config.

- **REQ-PLAT-001** Only git and Python: `scripts/pm` and the adapter hooks MUST NOT run any program but `git` and Python itself.
- **REQ-PLAT-002** Standard library only: `scripts/pm` and the adapter hooks MUST import only Python 3.9+ standard library modules.
- **REQ-PLAT-003** Tool-neutral core: skills, rules and templates MUST NOT use tool-specific terms other than `${CLAUDE_PLUGIN_ROOT}`.
- **REQ-PLAT-004** Attribution: the plugin MUST NOT set a commit identity or attribution; each committer's own config decides.
- **REQ-PLAT-005** No `bin/`: the plugin MUST NOT have a top-level `bin/` directory (claude.ai and Cowork refuse plugins with one).
- **REQ-PLAT-006** Plugin paths resolve: every `${CLAUDE_PLUGIN_ROOT}/<path>` in skills, rules and templates MUST name a file in the plugin.
- **REQ-PLAT-007** Skill identity: each skill's `name` MUST match its directory, and its description MUST name `/pm:<name>`.
- **REQ-PLAT-008** Skill references resolve: every `/pm:<name>` in skills, rules and templates MUST name a skill that exists.
- **REQ-PLAT-009** One version: `plugin.json`'s version MUST equal the newest `CHANGELOG.md` entry, and `marketplace.json` MUST NOT carry a version.
- **REQ-PLAT-010** Changelog rules: `CHANGELOG.md` entries MUST follow "Releases" in `CONTRIBUTING.md`, which the changelog's header comment points to.
- **REQ-PLAT-011** Python detection: `scripts/pm` run directly, and the adapter hooks, MUST run under the first of `python3` and `python` on the PATH that is Python 3.9+; if neither is, then they MUST fail with a message saying so.
- **REQ-PLAT-012** Plain skill descriptions: a skill's description MUST NOT contain `<` or `>` (claude.ai strips them and warns about XML tags).

## Configuration (CONF)

How `pm` finds a project's root and merges its shared and per-machine settings.

- **REQ-CONF-001** Project root: when a command runs inside a project, `pm` MUST use the nearest `pm.conf` at or above the directory the command runs in.
- **REQ-CONF-002** Outside a project: if no `pm.conf` is found, then `pm check` MUST exit 2 and say so.
- **REQ-CONF-003** git-config format: `pm` MUST read `pm.conf` and `pm.local.conf` with `git config -f`; if one is malformed, then `pm` MUST stop with an error naming it.
- **REQ-CONF-004** Local overrides: values in `pm.local.conf` MUST override `pm.conf` key by key.
- **REQ-CONF-005** Clone paths: `pm` MUST locate a repo's clone only by its full `repo.<name>.path` (`~` and `{meta}` expanded), never by joining a directory and the repo's name; if it's unset, then the repo has no clone on this machine.
- **REQ-CONF-006** Push policy: `pm push-policy <repo> <branch>` MUST return the policy of the first `repo.<name>.pushBranch` rule (`<glob> <ask|always|never>`) whose glob matches the branch, checking `pm.local.conf`'s rules before `pm.conf`'s; if none matches, then `repo.<name>.push`, or `ask` if that's unset; if a rule or `push` is malformed, then it MUST stop with an error naming it.

- **REQ-CONF-007** Meta mode: `pm` MUST read `meta.mode` as `separate` (the default) or `branch`; if it's anything else, then `pm` MUST stop with an error naming it.
- **REQ-CONF-008** Recorded plugin version: `pm` MUST read `plugin.version` as `<major>.<minor>`, and `0.1` where it's unset; if it's anything else, then `pm context` MUST say so, and any other command that reads it MUST stop with an error naming it.

## Project checks (CHK)

What `pm check` enforces on a project's files, without changing them or contacting a remote: the general mechanics first, then the checks file by file.

- **REQ-CHK-001** Levels: every check MUST take `level = error | info | off`, and only `error` findings MUST make `pm check` exit 1; if a level is invalid, then `pm` MUST stop with an error.
- **REQ-CHK-002** Limits: a check with a limit MUST read it from `check.<name>.max`; if it isn't a number, then `pm` MUST stop with an error.
- **REQ-CHK-003** Clean result: when nothing is wrong, `pm check` MUST print only `check: OK` and exit 0.
- **REQ-CHK-004** Read-only and offline: `pm check` without `--facts` MUST NOT change files or contact a remote.
- **REQ-CHK-005** Workstream README: each `workstreams/<name>/` MUST have a `README.md` with a `**Status:**` line that starts with a known status.
- **REQ-CHK-006** README sections: an open workstream's README MUST have Goal, Tasks and Handoff notes; a closed one MUST have Outcome, Decisions and Handoff notes.
- **REQ-CHK-007** Handoff size: handoff notes over `handoffLines.max` non-blank lines MUST be reported.
- **REQ-CHK-008** Done tasks: done tasks over `doneTasks.max` bytes in a README SHOULD be reported, at `info` level by default.
- **REQ-CHK-009** Branches table: each `## Branches` row MUST have the five columns, a repo from `pm.conf` and a state of `open`, `merged` or `dropped`; a cell written as one code span MUST be read without its backticks.
- **REQ-CHK-010** Dashboard rows: `STATUS.md` MUST have exactly one row per workstream and no other rows; each row's status MUST match the README's, and its notes MUST be within `statusNotes.max`.
- **REQ-CHK-011** Waiting on: a README's `**Waiting on:**` line and a `- <name>:` line in `STATUS.md`'s "Waiting on" MUST exist together or not at all; any other shape of a "Waiting on" line or heading (`**Waiting on Alex:**`, `## Waiting on Alex`) MUST be reported.
- **REQ-CHK-012** Last updated: while `STATUS.md` has uncommitted edits, its `Last updated` MUST be today.
- **REQ-CHK-013** TODO hygiene: `TODO.md` MUST have no done items and no line over `todoLines.max`.
- **REQ-CHK-014** Decisions index: `DECISIONS.md` entry names MUST be unique, MUST NOT end in a date, and its index MUST list exactly the entries.
- **REQ-CHK-015** Links: relative Markdown links MUST resolve; links inside code MUST be ignored.
- **REQ-CHK-016** Bare IDs: where `check.bareIds.pattern` is set, an ID matching it MUST NOT be cited without its name in the files every session reads.
- **REQ-CHK-017** Unrecorded project meta: `pm check` SHOULD report the project meta's uncommitted changes and unpushed commits as info.

## Fact checks (FACT)

What `pm check --facts` checks against the repos' clones and remotes: claims in the project's current text, and its `open` branches.

- **REQ-FACT-001** What counts as current: `pm` MUST treat as current `STATUS.md`, the reference directory's files that git doesn't ignore (`meta.reference`, default `reference/`), and each README's Status and Depends lines, handoff notes and open tasks; it MUST NOT check done tasks and decisions as current.
- **REQ-FACT-002** No clone: if a repo has no clone on this machine, then `pm` MUST skip it and say so as info.
- **REQ-FACT-003** Branch and worktree: an `open` Branches row's branch MUST exist in the repo's clone, checked out in the clone or one of its worktrees (as `git worktree list` reports them).
- **REQ-FACT-004** Remote-only branch: if an `open` row's branch exists only on the remote, then `pm` MUST report it as info rather than as a missing worktree.
- **REQ-FACT-005** Pushed: an `open` row's branch MUST be on the remote, with no unpushed commits.
- **REQ-FACT-006** Behind base: an `open` row's branch more than `behindBase.max` commits behind its base MUST be reported.
- **REQ-FACT-007** Done workstreams: a `done` workstream MUST NOT have `open` Branches rows.
- **REQ-FACT-008** Unclaimed branches: branches no workstream claims SHOULD be reported as info, except the project meta's own branch where `meta.mode` is `branch`.
- **REQ-FACT-009** Hashes: commit hashes cited in current text (7–12 or 40 hex characters in a code span) MUST resolve in some repo on the machine; if one that's all decimal digits resolves in none, then `pm` MUST report it as info, since it's more likely an ID than a hash.
- **REQ-FACT-010** Past dates: "until", "by", "due" and similar dates in current text MUST NOT be past.
- **REQ-FACT-011** Waits on done: current text MUST NOT wait on a `done` workstream.
- **REQ-FACT-012** Pointers: a `` `repo:path#heading` `` pointer MUST name a file on the repo's `pointerBranch` (default: its default branch) and, if it has a `#heading`, a heading in that file. A trailing line citation (`` `repo:path:22-28,43` ``) MUST be read as the file before it; a path abbreviated with `...` MUST NOT be checked.

- **REQ-FACT-013** Meta mode: `pm check --facts` MUST report a `meta.mode` of `branch` when no repo's clone on this machine shares the project meta's git repository, and a `meta.mode` of `separate` when one does.

## Init (INIT)

What `pm init` creates, and what it must never overwrite or commit.

- **REQ-INIT-001** Skeleton: `pm init` MUST create a project that passes `pm check`.
- **REQ-INIT-002** No overwrite: if `pm.conf` or any template file already exists, then `pm init` MUST refuse and change nothing.
- **REQ-INIT-003** Keep existing: where `--keep-existing` is given, `pm init` MUST add only the missing files.
- **REQ-INIT-004** Instructions file: `pm init` MUST create `AGENTS.md` and no tool-specific instructions file, and MUST NOT copy the core rules into the project.
- **REQ-INIT-005** Local files ignored: `pm init` MUST gitignore `pm.local.conf`, `raw/` and `.gitlock`, adding to an existing `.gitignore` rather than replacing it, and skipping a line an existing rule already covers (`/raw/`, `raw/*` or `raw/**` cover `raw/`), so the existing rule's negations keep working.
- **REQ-INIT-006** No machine paths committed: files `pm init` creates for committing MUST NOT contain the machine's paths.
- **REQ-INIT-007** Repos recorded: the init skill MUST write a `[repo "<name>"]` section to `pm.conf` for each repo the user names, and each clone it finds on this machine as `repo.<name>.path` in `pm.local.conf`. Verified by review: an init run.
- **REQ-INIT-008** Version recorded: `pm init` MUST set `plugin.version` in `pm.conf` to the installed plugin's `<major>.<minor>`.

## Adopt (ADOPT)

Moving an existing project to `pm`, with the user approving each step and nothing lost.

- **REQ-ADOPT-001** Read-only survey: `pm adopt --survey` MUST NOT change anything in the project, ignored files included.
- **REQ-ADOPT-002** Survey content: the survey MUST report git state, layout gaps, existing skills, numbered decisions, old-shape lines, and every check as it would run once adopted, naming the checks that found nothing to check.
- **REQ-ADOPT-003** Working directory: before writing any file, the adopt skill MUST have the user agree to a working directory; the draft plan and file backups MUST live there. `pm adopt --plan` MUST print the draft's path in the default working directory and create nothing. Default is `<project-dir>/.pm/adopt/` (which is also added to the repo's `.git/info/exclude` file, not `.gitignore`).
- **REQ-ADOPT-004** Approval: the adopt skill MUST NOT commit before the user approves the plan, and each step MUST wait on the user's OK. Verified by review: an adopt pilot.
- **REQ-ADOPT-005** Nothing lost: every rule and check of the old system MUST be kept, mapped, or listed as dropped. Verified by review: an adopt pilot's diff of old rules against the result.
- **REQ-ADOPT-006** Rollback point: before the adopt skill's first change to a git repository, it MUST tag the old state with a local tag and MUST NOT push that tag without permission. Verified by review: an adopt pilot's tags.
- **REQ-ADOPT-007** No existing git repo: if the project isn't already a git repository, then the adopt skill MUST warn the user to back it up, and MUST NOT change anything until the user confirms a backup or accepts the risk. Verified by review: an adopt run on a directory without git.
- **REQ-ADOPT-008** Untracked files: before the adopt skill changes a file that git doesn't track, it MUST back it up. Verified by review: an adopt pilot's plan, under "Rollback".
- **REQ-ADOPT-009** No push until confirmed: the adopt skill MUST NOT push the project before the user confirms the finished result. Verified by review: an adopt pilot's remote.
- **REQ-ADOPT-010** Conflicting rules: the adopt plan MUST list each existing rule that contradicts the core rules or the adopt skill, and the user MUST decide each one; until the user confirms the result, the adopt skill MUST win on committing, pushing, tagging and branching. Verified by review: an adopt pilot's plan, under "Conflicts".

## Session state (CTX)

What `pm` tells a session about its project, and how it keeps the project meta in step: context at start, sync to catch up, dirty before compacting or handing off.

- **REQ-CTX-001** Context contents: `pm context` MUST give the core rules, the adapter's glossary, who the session acts for, whether the project meta is behind, and the count of open lessons.
- **REQ-CTX-002** Context cap: `pm context` output MUST NOT exceed 10,000 characters.
- **REQ-CTX-003** Sync: when the project meta is behind and clean, `pm sync` MUST fast-forward it; if it has diverged, then `pm sync` MUST exit 1 without merging.
- **REQ-CTX-004** Unrecorded work: `pm dirty` MUST report uncommitted or unpushed meta, and `open` branches with uncommitted or unpushed work, and exit 1 if there is any.

## Plugin upgrades (UPG)

How a project follows plugin releases: semver says how far apart the plugin and the project are, and the upgrade skill closes the gap.

- **REQ-UPG-001** Installed version: `pm` MUST take the installed version from `.claude-plugin/plugin.json` in the plugin root it finds from its own resolved path; if it can't read a `<major>.<minor>` there, then `pm context` MUST say so, and any other command that needs it MUST stop with an error naming the file.
- **REQ-UPG-002** Gap: `pm` MUST compare the recorded version with the installed version's `<major>.<minor>`: equal is no gap; a different major, or below 1.0 a different minor, is a major gap; any other difference is a minor gap.
- **REQ-UPG-003** Direction: when the recorded version is ahead of the installed one, `pm` MUST tell the user to update the plugin, not to run the upgrade skill.
- **REQ-UPG-004** Context: while there's a minor gap, `pm context` MUST tell the session to suggest `/pm:upgrade` at the next natural break; while there's a major gap, it MUST tell the session to make no project meta changes, other than through `/pm:upgrade`, until the gap is closed.
- **REQ-UPG-005** Check: `pm check` MUST report a major gap at its `pluginVersion` level and a minor gap as info.
- **REQ-UPG-006** Version command: `pm version` MUST print the recorded and installed versions and the gap; `--record` MUST set `plugin.version` to the installed `<major>.<minor>` and change nothing else; if the recorded version is ahead, then `--record` MUST refuse.
- **REQ-UPG-007** Safe start: the upgrade skill MUST refuse to start while the project meta has uncommitted changes or another holder's lock, and MUST hold the project meta's lock while it changes the project meta. Verified by review: the `upgrade` skill's steps.
- **REQ-UPG-008** Changelog-driven: the upgrade skill MUST read every changelog entry in the gap and the upgrade docs they link to, from the installed plugin, propose this project's changes with their reasons, wait for the user's approval, commit each step separately, and record the new version only once `pm check` passes. Verified by review: the `upgrade` skill's steps.
- **REQ-UPG-009** Semver contract: each release MUST bump the version the plugin README's "Releases" section requires, and a change a project must follow MUST ship in a major release (below 1.0, a minor one), with release notes that say what a project must change. Verified by review: each release PR, against the README's "Releases".

## Hooks (HOOK)

What the agent tool's hooks do at session start, at compaction, and when a session switches into a worktree; the git-write guard is under Git lock.

- **REQ-HOOK-001** Silent outside: outside a pm project, the hooks MUST NOT output anything.
- **REQ-HOOK-002** Session start: when a session starts in a project, the hook MUST inject `pm context` and export the session id as `PM_SESSION`.
- **REQ-HOOK-003** Manual compact: when the user compacts manually while `pm dirty` reports unrecorded work, the hook MUST block that compaction and let the next one through.
- **REQ-HOOK-004** Automatic compact: the hook MUST NOT block an automatic compaction.
- **REQ-HOOK-005** Worktree switch: in a pm project, the hook MUST deny switching the session's directory into a worktree while `worktrees.switch` is off (the default), and MUST allow it while it's on.

## Git lock (LOCK)

Keeping sessions from writing to a git checkout while another holder works in it.

- **REQ-LOCK-001** Exclusive lock: if another holder holds a checkout's `.gitlock`, then `pm lock` MUST fail and `pm unlock` MUST NOT remove it.
- **REQ-LOCK-002** Session holder: `pm lock` MUST name the session as holder, from `PM_SESSION` or the agent tool's session id, and fall back to `user@host` only outside a session.
- **REQ-LOCK-003** Write guard: while another session holds a checkout's lock, the hook MUST deny git writes there, and MUST allow reads and the holder's own writes.
- **REQ-LOCK-004** Command parsing: the write guard MUST find git writes behind `cd`, `-C`, environment prefixes and compound commands.
- **REQ-LOCK-005** Lock kept out of status: when `pm lock` takes a lock in a checkout whose git doesn't already ignore `.gitlock`, it MUST add `.gitlock` to the repository's shared `info/exclude` file (in `git rev-parse --git-common-dir`), and MUST NOT change any tracked file.

## Core rules and skills (RULE)

What the loaded rules and the shipped skills make every session do.

- **REQ-RULE-001** Core rules size: `rules/core.md` SHOULD stay under 5,000 bytes, since every session pays for it.
- **REQ-RULE-002** Overlays: every skill run inside an existing project meta MUST read `.pm/overlays/<skill>.md` first.
- **REQ-RULE-003** Decisions by name: decisions MUST be identified by their short names, not numbers.
- **REQ-RULE-004** Go-ahead: a session MUST NOT start a new milestone, workstream or larger task without a go-ahead from whoever asked for the work, or an owner. Verified by review: the core rules and skills say so.
- **REQ-RULE-005** Pull before checkpoint: the checkpoint routine MUST pull the project meta before committing. Verified by review: the `workstream` skill's checkpoint steps.
- **REQ-RULE-006** Switch back: the core rules MUST say that a session switched into a worktree under `worktrees.switch` switches back before editing the project meta.
- **REQ-RULE-007** History: the core rules MUST forbid rewriting history in any repo, the project meta included, without the user's consent, and MUST let a project's or user's own rules allow more. Verified by review: the core rules' Git section.

## Development mode (DEV)

How `pm` tells a plugin developer's session from a user's, so lessons about the plugin reach its developers.

- **REQ-DEV-001** Detection: `pm dev` MUST say `development` for a writable checkout root, `release` for a plugin cache or non-checkout, and `unsure` otherwise.
- **REQ-DEV-002** Recorded answer: where this machine has a recorded answer for the plugin's path, `pm dev` MUST give that answer instead of detecting.
- **REQ-DEV-003** Lessons for the plugin: where the plugin isn't in development mode, a session SHOULD record a generic lesson in `.pm/lessons.md`. Verified by review: the core rules say so ("Skills improve themselves").
