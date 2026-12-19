# Getting started

This guide installs `pm`, creates a project, and walks through a first working session.
To convert a project that already keeps its own status or decision files, see [Adopting an existing project](adopting.md) instead.

## Requirements

- Claude Code (the only agent tool with an adapter so far).
- `git`.
- Python 3.9 or newer, standard library only, as `python3` on the `PATH`.
- Linux or macOS. Windows isn't supported.

## Install

In Claude Code (2.1.275 or later):

```text
/plugin install pm --marketplace zhimsel/agentic-project-manager
```

On an older Claude Code, add the marketplace first:

```text
/plugin marketplace add zhimsel/agentic-project-manager
/plugin install pm@agentic-project-manager
```

Everyone who works on a project, on every machine, needs the plugin enabled.
To enable it for one project only, commit it in that project's `.claude/settings.json` (`enabledPlugins` and `extraKnownMarketplaces`).

The skills run the CLI as `${CLAUDE_PLUGIN_ROOT}/scripts/pm`.
To run it yourself as a bare `pm`, link that script onto your `PATH`.

## Concepts

A **project** is one meta repo holding plain Markdown files, apart from the code repos it touches:

| File                        | Holds                                                                    |
| --------------------------- | ------------------------------------------------------------------------ |
| `pm.conf`                   | Project config, committed ([reference](configuration.md)).               |
| `pm.local.conf`             | Per-machine config (where repos live, who you are), gitignored.          |
| `AGENTS.md`                 | The project's own rules: context, goals, repos, conventions.             |
| `STATUS.md`                 | The dashboard: one row per subproject, what's next, what waits on whom.  |
| `DECISIONS.md`              | Cross-cutting decisions, each with its reason.                           |
| `TODO.md`                   | Small items with no subproject home.                                     |
| `projects/<name>/README.md` | One **subproject** (a workstream): goal, tasks, decisions, handoff note. |

Sessions read these files at the start, keep them current while working, and leave a short **handoff** snapshot at the end, so the next session resumes from files rather than from memory.
Git keeps the history; the files hold only the current state.
[design.md](design.md) explains the reasoning.

## Create a project

1. Make an empty directory for the meta repo, start Claude Code in it, and run `/pm:init`.
2. Answer its interview, one question at a time: the project's name, your handle and name, where the meta lives (its own repo, or a branch of your main code repo), the code repos it touches, external docs, and the goals.
3. Review the files it shows you; it commits them after your go-ahead.
4. Let it set up a first subproject, or skip that for now.

Then finish two things `/pm:init` leaves to you:

- Add each code repo to `pm.conf`, so branch tables and `pm check --facts` know them:

  ```ini
  [repo "infra"]
  	defaultBranch = main
  ```

- Tell `pm` where your clones live on this machine, in `pm.local.conf`:

  ```ini
  [local]
  	root = ~/dev
  	me = alex
  ```

  `/pm:init` already writes `me`; `root` is the directory that holds your clones (`~/dev/infra` above).

Sessions start in the meta repo, so give them access to the code repos as extra directories (`--add-dir`, or `additionalDirectories` in the project's `.claude/settings.json`).

## Work on a subproject

Start each session in the meta repo with `/pm:project <name>` (a prefix or a close match is enough).
The session syncs the meta, runs the checks, reads the dashboard and the subproject's README, and reports the status, the last handoff and a proposed next step in a few lines.
It then waits for your go-ahead before starting anything new.

While it works, it ticks tasks off and commits them, records decisions with their reasons, and lists the branches it opens in the README's `## Branches` table.

At a natural break, run `/pm:handoff`.
It brings the files up to date, makes sure nothing lives only in the conversation (uncommitted work, open questions), and says whether `/compact` or `/clear` fits next.
Compact when the next task builds on this one; clear at a milestone, then start again with `/pm:project <name>`.

## Other skills

| Skill             | Use it to                                                                                       |
| ----------------- | ----------------------------------------------------------------------------------------------- |
| `/pm:coordinator` | See the whole project: status across subprojects, what waits on whom, dated items, what's next. |
| `/pm:refresh`     | Catch a running session up after the rules or meta changed under it.                            |
| `/pm:prune`       | Run a hygiene pass: fix what the checks flag, collapse logs back into snapshots.                |
| `/pm:self-review` | Review the project's own rules, skills and checks, and suggest improvements.                    |
| `/pm:adopt`       | Convert an existing project ([guide](adopting.md)).                                             |

## Checks

`pm check` checks the project files (a README per subproject, a dashboard row that matches it, short handoffs, working links, and more); `pm check --facts` also checks them against the code repos on this machine.
Sessions run them at the start and at each checkpoint.
Each check can be relaxed to `info` or turned `off` in `pm.conf`: see [Configuration](configuration.md#checks).
