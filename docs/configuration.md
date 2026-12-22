# Configuration

A project has two config files at its root, both in git-config format (edit them by hand or with `git config -f <file>`):

- `pm.conf`, committed: what's true for everyone. Its presence marks the directory as a pm project.
- `pm.local.conf`, gitignored: what differs per machine or person. Any key set here overrides the same key in `pm.conf`.

Section and key names are case-insensitive; subsection names (a repo's or a check's name, in quotes) are case-sensitive.
Unknown keys are ignored.

## Keys

### `project`, `person`, `local`

| Key                    | Default          | Meaning                                                                                     |
| ---------------------- | ---------------- | ------------------------------------------------------------------------------------------- |
| `project.name`         | directory's name | The project's name.                                                                         |
| `person.<handle>.name` | the handle       | A person's display name; the handle is how "Waiting on" lists name them.                    |
| `person.<handle>.role` | `collaborator`   | `owner` or `collaborator`. Owners give go-aheads for work they didn't ask for.              |
| `local.me`             | unset            | Which person this machine's sessions act for (in `pm.local.conf`). Unset, the session asks. |

### `plugin`

| Key              | Default | Meaning                                                                                                                               |
| ---------------- | ------- | ------------------------------------------------------------------------------------------------------------------------------------- |
| `plugin.version` | `0.1`   | The plugin's `<major>.<minor>` this project was last brought up to. `pm init` sets it, `/pm:upgrade` moves it; don't edit it by hand. |

### `meta`

| Key              | Default     | Meaning                                                                                                         |
| ---------------- | ----------- | --------------------------------------------------------------------------------------------------------------- |
| `meta.mode`      | `separate`  | `separate` (the project meta is its own repo) or `branch` (an unrelated branch of a code repo); see `metaMode`. |
| `meta.push`      | unset       | `always` or `ask`: whether sessions may push the project meta without asking. Unset, they push only when asked. |
| `meta.reference` | `reference` | The shared reference directory (inventories, query recipes), if it can't be called `reference/`.                |

### `repo "<name>"`

One section per code repo the project touches.
Any key registers the repo; branch tables and `pm check --facts` only know registered repos.

| Key             | Default         | Meaning                                                                                                                                       |
| --------------- | --------------- | --------------------------------------------------------------------------------------------------------------------------------------------- |
| `defaultBranch` | `main`          | The repo's main branch.                                                                                                                       |
| `path`          | unset           | The clone's full path on this machine, in `pm.local.conf`; `~` and `{meta}` are expanded. Unset: no clone here.                               |
| `pointerBranch` | `defaultBranch` | The branch `` `repo:path#heading` `` pointers in the project files are checked against.                                                       |
| `push`          | unset           | `ask`, `always` or `never`: whether sessions may push a branch no `pushBranch` rule matches. Unset means ask.                                 |
| `pushBranch`    | none            | `<glob> <policy>`, repeatable: one branch pattern's policy. `pm.local.conf`'s rules are checked before `pm.conf`'s, and the first match wins. |

### `worktrees`

| Key                | Default | Meaning                                                                   |
| ------------------ | ------- | ------------------------------------------------------------------------- |
| `worktrees.switch` | `false` | Whether sessions may switch their working directory into a code worktree. |

A clone's path is always a full path, never built from a directory plus the repo's name: names and directories can hold any character a separator would use.
A repo with no `path` on this machine counts as "no clone here": `pm check --facts` skips it and says so.
Worktrees aren't configured: `pm` finds a branch's worktree with `git worktree list`.
Where clones and worktrees usually live is prose, in `AGENTS.md` or your own instructions, for sessions looking for a clone; once one is found and used, its path goes in `pm.local.conf`.

### `features`

| Key                     | Default | Meaning                                                                                                                                                                                   |
| ----------------------- | ------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `features.externalDocs` | `false` | The project keeps docs outside the project meta (a notes vault, a wiki) that the coordinator keeps current; where they live and how they're edited goes in `.pm/overlays/coordinator.md`. |

`meta.push`, `repo.<name>.push`, `repo.<name>.pushBranch` and `features.externalDocs` are read by the sessions following the skills, not enforced by code.
A glob's `*` matches `/` too, so `feature/*` covers `feature/a/b`; a machine's own rule for a pattern (in `pm.local.conf`) beats the shared one for the same pattern.

## Checks

Each check has a `level`: `error` (fails `pm check`), `info` (printed, doesn't fail) or `off`.
Some also take a `max`.

```ini
[check "handoffLines"]
	level = info
	max = 20
```

`pm check`:

| Check           | Default        | Flags                                                                                                                                               |
| --------------- | -------------- | --------------------------------------------------------------------------------------------------------------------------------------------------- |
| `readme`        | error          | A `workstreams/<name>/` directory without a `README.md`.                                                                                            |
| `statusLine`    | error          | A README without a `**Status:**` line starting with `idea`, `not started`, `planning`, `in progress`, `blocked` or `done`.                          |
| `sections`      | error          | An open README missing `## Goal`, `## Tasks` or `## Handoff notes` (a closed one: `## Outcome`, `## Decisions`, `## Handoff notes`).                |
| `handoffLines`  | error, max 15  | A handoff note longer than `max` lines.                                                                                                             |
| `statusRow`     | error          | A workstream without a `STATUS.md` row, a row without a workstream, or statuses that disagree.                                                      |
| `statusNotes`   | error, max 250 | A dashboard row's notes longer than `max` characters.                                                                                               |
| `waitingOn`     | error          | A README's `**Waiting on:**` line without a matching line in `STATUS.md`'s "Waiting on", the reverse, or another shape of either.                   |
| `lastUpdated`   | error          | A changed `STATUS.md` whose `Last updated:` isn't today.                                                                                            |
| `todoDone`      | error          | A ticked item left in `TODO.md`.                                                                                                                    |
| `todoLines`     | error, max 500 | A `TODO.md` line longer than `max` characters.                                                                                                      |
| `links`         | error          | A relative Markdown link to a file that doesn't exist.                                                                                              |
| `doneTasks`     | info, max 2048 | A README whose done tasks take more than `max` bytes.                                                                                               |
| `branches`      | error          | A `## Branches` table row with the wrong columns, an unregistered repo, or a state other than `open`, `merged`, `dropped`.                          |
| `decisions`     | error          | Duplicate decision names in `DECISIONS.md`, a date in a name, or an index that doesn't match the entries.                                           |
| `bareIds`       | error          | An old-style ID cited alone; does nothing until `pattern` is set (a regex; write `[0-9]`, not `\d`).                                                |
| `pluginVersion` | error          | A major gap between `plugin.version` and the installed plugin (run `/pm:upgrade`, or update the plugin if `pm.conf` is ahead); a minor gap is info. |

`pm check --facts` adds, using the clones on this machine (it fetches them first):

| Check          | Default       | Flags                                                                                           |
| -------------- | ------------- | ----------------------------------------------------------------------------------------------- |
| `worktrees`    | error         | An `open` branch that doesn't exist, or isn't checked out in the clone or any of its worktrees. |
| `remoteBranch` | error         | An `open` branch not on the remote.                                                             |
| `unpushed`     | error         | An `open` branch with unpushed commits.                                                         |
| `behindBase`   | error, max 50 | An `open` branch more than `max` commits behind its base.                                       |
| `doneBranches` | error         | An `open` branch in a `done` workstream.                                                        |
| `unclaimed`    | info          | A local branch no workstream lists.                                                             |
| `pointers`     | error         | A `` `repo:path#heading` `` pointer to a file or heading that doesn't exist.                    |
| `hashes`       | error         | A commit hash (7–12 or 40 hex characters) in current text that no repo has.                     |
| `pastDates`    | error         | An "until", "by" or "due" date in current text that has passed.                                 |
| `waitsOnDone`  | error         | Current text waiting on a workstream that's `done`.                                             |
| `metaMode`     | error         | A `meta.mode` that doesn't match whether the project meta is a branch of a repo in `pm.conf`.   |

"Current text" is the part of the files that claims to be current: `STATUS.md`, the reference directory, each README's status and depends lines, handoff note and open tasks.

## The CLI

Skills run `${CLAUDE_PLUGIN_ROOT}/scripts/pm`; every command takes an optional project path (default `.`) and exits 2 outside a pm project.

| Command                          | Does                                                                                                |
| -------------------------------- | --------------------------------------------------------------------------------------------------- |
| `pm check [--facts]`             | The checks above. Exit 1 on errors.                                                                 |
| `pm init`                        | Create the project skeleton (writes; no commit). `/pm:init` runs it.                                |
| `pm adopt --survey` / `--plan`   | Survey an existing project, or print the adopt draft's default path (read-only).                    |
| `pm context [--adapter <name>]`  | What the session-start hook injects: core rules and this session's state.                           |
| `pm sync`                        | Fetch the project meta and fast-forward it when it's behind and clean (writes).                     |
| `pm dirty`                       | Unrecorded work: uncommitted or unpushed project meta, unpushed workstream branches. Exit 1 if any. |
| `pm push-policy <repo> <branch>` | Whether sessions may push that branch (`ask`, `always` or `never`), and the rule that decided it.   |
| `pm lock` / `pm unlock`          | Take or release a checkout's `.gitlock`, which pauses other sessions' git writes there.             |
| `pm dev [--record yes\|no]`      | Whether the plugin runs from a writable checkout (development mode).                                |
| `pm version [--record]`          | Recorded and installed plugin versions, and the gap; `--record` records the installed (writes).     |

## Files outside the project

- `${XDG_CONFIG_HOME:-~/.config}/agentic-project-manager/config`: `pm dev --record` answers, per plugin path.
