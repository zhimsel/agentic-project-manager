# Design

This doc explains how this plugin works (and why).

For technical specifications on how the plugin behaves, as testable requirements: [spec.md](spec.md).

Choices that differ because the plugin supports several people working on one project are marked **[multi-user]**.

## Problem

Agent sessions are short-lived and forget; large projects are long-lived and span many repos, branches and machines.
This plugin keeps a project's state in plain files in git, apart from the code, and gives sessions the routines to read it at start, keep it current while working, and leave a clean snapshot at the end.

It grew out of a few weeks of running one multi-repo infrastructure refactor this way.
What held up there, and is kept:

- State in files, history in git: snapshots get rewritten, logs don't pile up.
- Prose rules that keep being broken become checks or hooks.
- Short sessions, resumed from files, over long sessions that compact repeatedly.
- Work proceeds milestone by milestone, with a person's go-ahead between them.
- The skills improve themselves when they prove wrong.

## Concepts

| Term          | Meaning                                                                                                                                                   |
| ------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Project       | The project meta, one repo (or branch) holding the files below, plus the code repos it touches.                                                           |
| Workstream    | One stream of work with its own README: goal, scope, decisions, tasks, branches, handoff.                                                                 |
| Dashboard     | `STATUS.md`: one row per workstream, what's next, and what waits on each person.                                                                          |
| Decision      | A choice with its reason. Cross-cutting ones go in `DECISIONS.md`, local ones in the workstream's README.                                                 |
| Checkpoint    | Bringing the files up to date and committing them, so the session can end or compact safely.                                                              |
| Handoff       | The ~10-line snapshot in a workstream README that the next session starts from.                                                                           |
| Coordinator   | A session's mode that works on the project meta itself (cross-workstream status, priorities, reviews) rather than one workstream. Not a person or a role. |
| Lessons inbox | `.pm/lessons.md` in the project meta: proposed fixes to the plugin's skills from sessions that can't edit the plugin.                                     |

## Project layout

What `/pm:init` creates, and `/pm:adopt` converts an existing project into:

```text
pm.conf              project config (committed)
AGENTS.md            project rules, loaded natively by the agent tool
STATUS.md            dashboard
DECISIONS.md         cross-cutting decisions, kept current
TODO.md              small items with no workstream home
workstreams/
  <name>/README.md   one per workstream, from the template
  <name>/*.md        topic files
reference/           optional shared reference (inventories, query recipes); meta.reference renames it
.pm/
  overlays/<skill>.md   project additions to a plugin skill
  lessons.md            lessons inbox
  self-review-log.md    the self-review skill's run log
  adopt-plan.md         the adopt skill's approved plan, while a conversion is in progress
  templates/            optional overrides of the plugin's templates
.gitignore           raw/, .gitlock, pm.local.conf
```

The project's own rules (its context, goals, conventions for its repos) stay in `AGENTS.md`, which every agent tool already loads.
No `CLAUDE.md` by default, since current Claude Code loads `AGENTS.md`; `/pm:init` adds a one-line `@AGENTS.md` stub only for a Claude Code that doesn't (an old version, or the setting turned off), and tells the user how to update Claude Code or turn the setting on, which makes the stub unnecessary.
The plugin's core rules aren't copied in: the adapter injects them at session start, so a plugin update reaches every project.

### Meta home

Two modes, set in `pm.conf`:

- `separate` (default): the project meta is its own, separate git repo; sessions start in it and reach the target code repos through the tool's extra-directories setting.
  Claude Code doesn't load a code repo's own `CLAUDE.md` from an extra directory unless `CLAUDE_CODE_ADDITIONAL_DIRECTORIES_CLAUDE_MD=1` is set, so the `workstream` skill reads each touched repo's `AGENTS.md`/`CLAUDE.md` itself.
- `branch`: the project meta is an unrelated branch of the main code repo, checked out as a worktree beside it.
  Generally only used when one repo dominates; it costs a pointer in the code branch's `AGENTS.md` and a `.gitignore` per branch.

## Configuration

Committed `pm.conf` holds what's true for everyone; gitignored `pm.local.conf` holds what differs per machine or person, chiefly where repos are cloned. **[multi-user]**: local paths can't be committed once two people share a project.
The plugin system's `userConfig` could hold these too, but only hooks and skill text can read it, not the CLI run from a shell, and it ties the core to one tool.

Both files use git-config format, read with `git config -f`: every user already has `git`, so there's no parser to ship (compatible CLI tools, below).
The `.conf` extension is common enough for editors and readers; not `.ini`, since git-config's subsections and quoting aren't INI.

`pm.conf` sits at the project meta root, not in `.pm/`: it's the marker that makes a directory a pm project, found by walking up from the working directory (the session-start hook, the CLI), and a visible file at the root is the simplest thing to find and to notice.

```ini
[project]
	name = home-infra
[person "alex"]                ; [multi-user] replaces a hardcoded name; the subsection is the handle used in "Waiting on" lists
	name = Alex
	role = owner               ; owner | collaborator; owners give go-aheads by default
[plugin]
	version = 0.1              ; the plugin's major.minor this project was last brought up to (see "Following plugin releases")
[meta]
	mode = separate            ; separate | branch
	push = always              ; always | ask: may sessions push the project meta without asking
	reference = reference      ; the shared reference directory, if it can't be called reference/
[worktrees]
	switch = false             ; may sessions switch their directory into a code worktree (pm.local.conf may override)
[repo "infra"]
	defaultBranch = main
	push = ask                 ; ask | always | never: pushes of any branch no pushBranch rule matches
	pushBranch = main ask      ; repeatable <glob> <policy>; pm.local.conf's rules first, first match wins
	pushBranch = * always
	pointerBranch = main       ; optional: the branch `repo:path` pointers resolve on (default: defaultBranch)
[check "handoffLines"]         ; level: error | info | off, for gradual adoption
	level = error
	max = 15
[check "statusNotes"]
	level = error
	max = 250
[check "bareIds"]              ; IDs cited alone in the files every session reads; off without a pattern
	pattern = [DW][0-9]{1,2}   ; the project's old IDs; git-config rejects \d, so [0-9]
[features]
	externalDocs = false       ; external docs the coordinator keeps current (see below)
```

```ini
; pm.local.conf (gitignored)
[local]
	me = alex                  ; which person this machine's sessions act for
[repo "infra"]
	path = ~/dev/infra         ; the clone's full path on this machine; unset: no clone here
```

## Branch manifest

Each workstream README gets a `## Branches` table; row order is landing order, and State is `open`, `merged` or `dropped`:

```text
| Repo     | Branch        | Base         | Lands in     | State |
| -------- | ------------- | ------------ | ------------ | ----- |
| dotfiles | claude-module | nix-refactor | nix-refactor | open  |
| infra    | claude-module | main         | main         | open  |
```

A cell may be written as a code span (`` `infra` ``), as identifiers are everywhere else in the project meta; `pm` reads it without the backticks.

Clone paths are per machine and always full (`repo.<name>.path` in `pm.local.conf`), so nothing machine-specific is committed; they're never built from a root directory plus the repo's name, since names and directories can hold any character a separator would use.
Worktrees aren't configured at all: `pm` asks `git worktree list` where a branch is checked out, which is always current, so nothing can go stale.
Where clones and worktrees usually live is prose (`AGENTS.md` or the user's own instructions) that helps a session find a clone; once found and used, its path is recorded.
It replaces prose "Branches:" lines and a central repos inventory, and lives where the workstream's session already reads.
Plain `pm check` checks the tables' shape (columns, known repos, states); `pm check --facts` fetches the repos and flags:

- for `open` rows: missing branches or worktrees (on this machine), branches not on the remote, unpushed commits, branches far behind their base, and open branches of a `done` workstream;
- a `meta.mode` that doesn't match where the project meta lives (a branch of a repo in `pm.conf`, or its own repo);
- as info, branches in the repos that no workstream claims.

A repo with no clone on this machine is skipped, reported as info.
It also checks text that claims to be current (`STATUS.md`, the reference directory, each README's Status and Depends lines, handoff and open tasks):

- cited commit hashes resolve in some repo (one that's all digits and resolves nowhere is info: more likely a page or account ID);
- "until"/"by" dates aren't past;
- nothing waits on a `done` workstream;
- `` `repo:path#heading` `` pointers name a file (and heading) on the repo's default branch (or its `pointerBranch`).

An `open` branch that exists only on the remote (work from another machine) is reported as info, not as a `worktrees` issue.
`pm dirty` adds `open` branches with uncommitted changes or unpushed commits.

## Decisions without numbers

**[multi-user]** Numbered IDs (`D27`) collide when two people add decisions on separate branches, and the rule "never cite an ID alone" already makes names the real reference.
A decision's ID is its short name (`### Deploy from main`), unique within the file, cited as "deploy from main" with a link.
Its date goes on a `**Last changed:**` line under the heading, not in it: the heading is the link anchor, and a date there would change, breaking every link, each time the entry is edited in place.
The `decisions` check enforces unique names and an index matching the entries; `bareIds` flags old IDs (decision numbers, step or review numbers) cited without their name, once a project sets their pattern.
A decision that changes is edited in place, not superseded by a new entry: git keeps the history, and an append-only file bloats.

## Plugin repo layout

```text
.claude-plugin/
  plugin.json
  marketplace.json         this repo is its own marketplace
skills/<name>/SKILL.md     tool-neutral (Agent Skills format)
rules/core.md              always-apply rules, injected at session start
templates/                 project skeleton and workstream README
scripts/pm                 the CLI: init, check, context, sync, ...
scripts/python             runs the hooks with the first Python 3.9+ on the PATH
adapters/claude-code/
  glossary.md              generic terms mapped to this tool's names
  hooks.json
  hook.py                  the hooks, calling scripts/pm
docs/
tests/
```

The core is everything outside `adapters/` and `.claude-plugin/`.
Skills, rules and templates use generic wording ("ask the user", "delegate to a cheap model", "compact or clear the session"); the adapter's glossary, injected with the rules, maps those to the tool's names (`AskUserQuestion`, a Sonnet subagent, `/compact`).
A second tool gets its own adapter directory and manifest when a user needs it.

## The CLI: `pm`

It lives in `scripts/`, not the plugin's `bin/`: `bin/` would put it on the PATH, but claude.ai and Cowork refuse to install plugins that contain `bin/`.
Skills call it as `${CLAUDE_PLUGIN_ROOT}/scripts/pm` (substituted in skill text), hooks through the same variable; a user who wants a bare `pm` links it onto their PATH.

Priorities: compatibility first, maintainability second, capability third.
So it avoids tools that most users won't already have, and keeps config in a format `git` already reads (git-config) rather than something like TOML.

Language: Python 3.9+, standard library only, reading config through `git config`.
Some systems have only `python`, or an older `python3` ahead of a newer `python`, so neither name is assumed: the hooks run through `scripts/python`, and `scripts/pm` opens with a few lines that are both shell and Python, doing the same search when it's run directly.
Each uses the first of `python3` and `python` on the PATH that is 3.9 or newer, in shell builtins only.
`scripts/pm` doesn't call `scripts/python`: through a symlink (a bare `pm` on the PATH) it can't find its own directory without `readlink`.
It's present wherever `git` came from Apple's command-line tools and on mainstream Linux, and the `--facts` checks (joins across READMEs, repos and decisions) are far easier to maintain and test than in bash and awk.
Windows isn't supported; bash with POSIX tools would have been the choice if it were.

Commands, all read-only unless noted:

| Command                         | Does                                                                                                                                               |
| ------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------- |
| `pm check [--facts]`            | The project-file checks; `--facts` adds the checks against repos (manifest, pointers, hashes, past dates). Exit 1 on errors.                       |
| `pm context`                    | What the session-start hook injects: core rules, glossary, staleness warning, open lessons, who this session acts for.                             |
| `pm sync`                       | Fetch the project meta and report if it's behind; fast-forward when clean (writes).                                                                |
| `pm init` / `pm adopt --survey` | Skeleton creation (writes); read-only survey of an existing project (`--plan`: its plan's draft).                                                  |
| `pm dev`                        | Whether the plugin runs from a checkout (development mode), from where the script itself lives.                                                    |
| `pm lock` / `pm unlock`         | Take or release a checkout's `.gitlock`, held by this session (writes); never someone else's. Locking adds it to `info/exclude` if not ignored.    |
| `pm dirty`                      | Unrecorded work: uncommitted or unpushed meta, unpushed workstream branches. Used by the pre-compact hook and `/pm:handoff`.                       |
| `pm push-policy`                | Resolves a repo branch's push policy from its `pushBranch` rules (`pm.local.conf`'s first) and `push`, so sessions don't each work out glob order. |
| `pm version [--record]`         | The plugin version the project records, the installed one, and the gap; `--record` records the installed one (writes).                             |

## Skills

Invoked as `/pm:<name>`:

| Skill         | Job                                                                                                             |
| ------------- | --------------------------------------------------------------------------------------------------------------- |
| `workstream`  | Start (check, read, report, wait for go-ahead unless given instructions), work, checkpoint, close a workstream. |
| `coordinator` | Cross-workstream status, waiting items, dated items, what's next; maintains docs if enabled.                    |
| `handoff`     | Before a compact or clear: checkpoint, nothing left only in context, then say which fits.                       |
| `prune`       | Hygiene pass: fix what checks flag, collapse logs into snapshots, promote lessons and memory.                   |
| `self-review` | Review the project system itself (rules, skills, checks), ranked; apply after go-ahead.                         |
| `refresh`     | Catch a running session up on rules and project meta that changed since it started.                             |
| `init`        | Create a project: interview, skeleton, config, first commit.                                                    |
| `adopt`       | Convert an existing project: survey, mapping, go-ahead, one commit per step, checks clean.                      |
| `upgrade`     | Bring the project up to the installed plugin: read the changelog in the gap, propose, apply per step, record.   |

Every skill reads `.pm/overlays/<name>.md` first when it exists: the project's additions, which win over the skill where they conflict.
Skills keep no changelogs: they would cost tokens on every load, and git log holds the history.

### Adopting an existing project

`/pm:adopt` is read-only until the user approves: `pm adopt --survey` reads the project, and the plan is drafted in a working directory the user picks before anything is written: by default `.pm/adopt/` (`pm adopt --plan` prints the draft's path there), kept out of git through `info/exclude`, so nothing tracked changes before the go-ahead and nothing sensitive leaves the project unless the user sends it elsewhere.
The plan holds the survey, the interview's answers, the mapping (each existing file to its new place, or dropped, and why) and the steps, one commit each; a later session resumes from it instead of surveying again, re-surveying only what changed since.
Once approved, the first steps commit the old state as is and move the plan into `.pm/adopt-plan.md`; every commit waits on the user's OK, and the last step deletes the plan.
Every step stays reversible until the user confirms the result: the old state gets a local tag, files git doesn't track are backed up into the working directory before they change, and nothing is pushed until then, so a rollback is a local reset; a directory that isn't a git repo gets a backup warning the user must answer first.
The project's old rules stay loaded during the conversion: the adopt skill wins on committing, pushing, tagging and branching, and every other rule that contradicts the core rules goes in the plan for the user to decide, so neither side wins silently.
Checks that still fail are set to `level = info`, each with a task to tighten it, so adoption needn't be a big-bang rewrite.

### Self-improvement

When a skill proves wrong in a session:

- **Generic lesson, development mode** (the plugin runs from a writable git checkout): edit the skill there, commit separately.
  `pm dev` detects it per machine, with nothing to configure: agent tools load a plugin under development in place (Claude Code's `--plugin-dir`, or a marketplace added from a local path) and copy release installs into a plugin cache.
  When it can't tell (a checkout's subdirectory, a read-only checkout), the session asks the user and records the answer with `pm dev --record`, so later sessions don't ask again.
  The answer goes in a user-level `~/.config/agentic-project-manager/config` (`$XDG_CONFIG_HOME`), keyed by the plugin's path: like the detection, it's per machine, not per project.
- **Generic lesson otherwise** (a release install, a cloud session): append it to `.pm/lessons.md`; a development-mode session or the maintainer promotes it upstream.
- **Project-specific lesson**: edit the overlay.

## Following plugin releases

The core rules, skills and checks reach every project with a plugin update, but the project's own files don't: a renamed directory, a new `pm.conf` key or a changed rule its `AGENTS.md` restates needs the project meta changed too.
One mechanism covers every kind of change, not just layout: semantic versioning says how far the plugin moved, and the `upgrade` skill works out and makes the project's side of it.
There's no layout version and no migration scripts: a project's files are prose that scripts can't safely rewrite (a blind rename once turned "`projects/` to `workstreams/`" into "`workstreams/` to `workstreams/`"), and semver already says how severe a change is.

`pm.conf` records the plugin's `major.minor` the project was last brought up to, as `plugin.version`; `pm init` writes it, and a missing one counts as 0.1 (the first release).
Patches never need project changes, so they aren't recorded and cause no commits.
At every session start `pm context` compares it with the installed version (from `plugin.json`, found through the CLI's own resolved path, since `pm` may be a symlink):

| Gap            | Context says                                            | `pm check`                                         |
| -------------- | ------------------------------------------------------- | -------------------------------------------------- |
| none, or patch | nothing                                                 | nothing                                            |
| minor          | suggest `/pm:upgrade` at the next natural break         | info                                               |
| major          | no project meta changes but `/pm:upgrade` until it runs | error (`pluginVersion`), so checkpoints can't pass |

Below 1.0 a minor bump counts as major, as Cargo treats 0.x versions: the plugin README tells 0.x users to expect breaking minor releases.
A recorded version ahead of the installed one (a collaborator upgraded the project first) gets the same levels, but the action is "update your plugin".
**[multi-user]**: the recorded version is committed, so one person's upgrade reaches everyone, and a session on an outdated plugin is told not to write to a project meta it no longer understands.
Reading the changelog is left to the skill, so sessions that don't upgrade don't pay for it.

The `upgrade` skill:

- refuses to start with uncommitted project meta changes or another session's lock, and is best run in a fresh session with no others working in the project, since moved files break the paths running sessions hold;
- reads every changelog entry in the gap, and the upgrade docs they link to (`docs/upgrades/`, for instructions too long for an entry), and reasons about its impact on this project: its config, rules, overlays and template overrides, its own skills, text in other repos and external docs that point into the project meta; release notes need no special section for it;
- proposes the changes, each with its reason, and waits for the user's approval; per-machine steps (ignored files to move on each clone) and edits other sessions own (code repos under their push policy, external docs) are listed apart from the project meta's commits;
- holds `pm lock` on the project meta, commits each step, runs `pm check` until it passes, then records the new version with `pm version --record`;
- tells the user which running sessions must restart or refresh.

So that projects can act on the version alone, the plugin follows semver strictly; the plugin README's "Releases" section says what each bump may contain, and `CONTRIBUTING.md` says what release notes must give the skill to reason with.
A development-mode checkout isn't detected: `plugin.json` changes only at release, so the developer follows changes by hand.
A hook that blocks project meta edits during a major gap waits until sessions are seen ignoring the context's halt.

## External docs

Some projects keep docs outside the project meta (a notes vault, a wiki) as people's reading surface.
`/pm:init` and `/pm:adopt` ask whether there are any; if so they set `features.externalDocs` and record where they live and how they're edited in the coordinator's overlay.
Workstream sessions list proposed doc changes under `## Doc updates` in their README; the coordinator applies them, or asks to, at milestones and checkpoints.
The plugin carries only that routine: the mechanism (paths, tools, style) is the project's, in its overlays, templates and rules.

## Hooks (Claude Code adapter)

| Event                                                         | Does                                                                                                                                                                                                                                          |
| ------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `SessionStart` (all sources: startup, resume, clear, compact) | Only in a pm project (a `pm.conf` up from cwd): inject `pm context` (capped at 10,000 characters), and export `PM_SESSION` (the session id) to the session's shell commands, so `pm lock` names this session as the holder. Silent elsewhere. |
| `PreCompact` (`manual`)                                       | If `pm dirty` finds unrecorded work, block once with what's missing; a second `/compact` goes through.                                                                                                                                        |
| `PreCompact` (`auto`)                                         | Never block (a full context could wedge); steer the summary to keep the handoff state.                                                                                                                                                        |
| `PreToolUse` (`Bash`)                                         | While `.gitlock` exists in a checkout and another session holds it, deny git writes there (best-effort parsing of the command line).                                                                                                          |
| `PreToolUse` (`EnterWorktree`)                                | Deny unless `worktrees.switch` is on: switching the session's directory blocks edits to the project meta. Where it's on, the core rules say to switch back before editing the project meta.                                                   |

When the session-start hook couldn't export `PM_SESSION`, `pm lock` takes the session id from `CLAUDE_CODE_SESSION_ID`, which Claude Code sets in every shell command; a lock named `user@host` would block its own session.

More rules move from prose into hooks or checks as they prove necessary, not up front.

## Core rules (injected)

Kept under 5,000 bytes, since every session pays for them:

- Pacing: no new milestone, workstream or larger task without a go-ahead from the person who asked for the work, or an owner. **[multi-user]**
- Sessions: start with `/pm:workstream <name>` or `/pm:coordinator`; offer `/pm:handoff` at natural break points; compact within a stream of work, clear at milestone boundaries (or pivots to other tasks where current context is not useful).
  Refresh and hand off before a clear; a fresh session that has to ask means the checkpoint missed something; rule changes reach running sessions through `/pm:refresh`.
- Files hold current state, git holds history: snapshot handoffs, one-line dashboard rows, one-line done tasks.
- Cite names, branches, files and tags, not (only) bare IDs or short hashes.
- No requester or date notes in prose; git has who and when.
- Where a rule goes: always-apply in `AGENTS.md`, one domain's procedure in a skill or overlay, shared reference in `reference/`.
- Git lock: `.gitlock` pauses local git operations from other sessions in a checkout. Used when doing git rebases, fast forwards, etc, to avoid two sessions clobbering each other.
  Others wait with a background watcher; people lock too; a stale lock is the user's to remove.
- Never rewrite history in any repo, the project meta included, without the user's consent; correct with `fixup!`/`amend!` commits.
  How much rewriting is fine differs by project and by person, so the core rule is the safe default, and a project's `AGENTS.md` or a user's own instructions loosen it.
- Pull before a checkpoint, so two people's checkpoints of one workstream don't conflict. **[multi-user]**

Attribution isn't a core rule: each committer's own git config and tool settings decide it. **[multi-user]**

## Multi-user summary

Everything marked **[multi-user]** above, in one list:

1. People and roles in `pm.conf`; "Waiting on" lists keyed by handle.
2. Machine paths in `pm.local.conf`, never committed.
3. Decision IDs are names, not numbers.
4. The go-ahead names who approves: whoever asked, or an owner.
5. Attribution from each committer's config, never set by the plugin.
6. Pull before every checkpoint; `pm sync` at session start warns when the project meta is behind.

Unchanged: `.gitlock` is local and uncommitted; the coordinator is a session mode, not a person.

## Not supported yet

- Adapters for other agentic systems (e.g. Codex).
- Domain skill patterns (collector and distillation, preview-confirm-apply-rollback): candidates for later, opt-in skills.

_Pull requests welcome!_
