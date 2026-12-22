# Getting started

This guide installs `pm`, creates a project, and walks through a first working session.
To convert a project that already keeps its own status or decision files, see [Adopting an existing project](adopting.md) after reading this guide for context.

## Requirements

- Claude Code (pull requests to support other tools are welcome: see [CONTRIBUTING.md](../CONTRIBUTING.md)).
- `git`.
- Python 3.9 or newer, standard library only, as `python3` or `python` on the `PATH`.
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

After updating the plugin, sessions tell you when a project needs `/pm:upgrade` to follow the new version: see [Releases](../README.md#releases).
Everyone on a project should run the same `major.minor` version.

## Concepts

A **project** is tracked in one repo, its **project meta**, holding various files for tracking project state/context/metadata (mostly in Markdown), separate from the code repos the project actually works on:

| File                           | Holds                                                                   |
| ------------------------------ | ----------------------------------------------------------------------- |
| `pm.conf`                      | Project config, committed ([reference](configuration.md)).              |
| `pm.local.conf`                | Per-machine config (where repos live, who you are), gitignored.         |
| `AGENTS.md`                    | The project's own rules: context, goals, repos, conventions.            |
| `STATUS.md`                    | The dashboard: one row per workstream, what's next, what waits on whom. |
| `DECISIONS.md`                 | Cross-cutting decisions, each with its reason.                          |
| `TODO.md`                      | Small items with no workstream home.                                    |
| `workstreams/<name>/README.md` | One **workstream**: goal, tasks, decisions, handoff note.               |

Sessions read these files at the start, keep them current while working, and leave a short **handoff** snapshot at the end, so the next session resumes from files rather than from memory.
Git keeps the history; the files hold only the current state.

The project meta can be a standalone git repo (local-only or with a remote), or it can be a side-branch, with unrelated history, of an existing repo (e.g. if a single repo dominates the downstream changes).

See [design.md](design.md) for more info on design specifics.

## Create a project

1. Make an empty directory for the project meta, start Claude Code in it, and run `/pm:init`.
   This directory will be where you run future sessions to continue the project.
2. Answer its interview, one question at a time: the project's name, your handle and name, where the project meta lives (its own repo, or a branch of your main code repo), the code repos it touches, external docs, and the goals.
3. Review the files it shows you; it commits them after your go-ahead.

`/pm:init` writes each code repo into `pm.conf`, and where its clone is on this machine into `pm.local.conf`, so branch tables and `pm check --facts` know them:

```ini
; pm.conf
[repo "infra"]
	defaultBranch = main
	push = ask
```

```ini
; pm.local.conf (gitignored)
[local]
	me = alex
[repo "infra"]
	path = ~/dev/infra
```

On another machine, sessions find the clones (your own instructions can say where they usually live) and add their paths to that machine's `pm.local.conf`.

Sessions start in the project meta, so give them access to the code repos as extra directories (`--add-dir`, or `additionalDirectories` in the project's `.claude/settings.json`).

## Run the project: the coordinator

`/pm:coordinator` is the main way to manage the project as a whole.
Start a session in the project meta with it, and it reads the dashboard, the recent history across the project meta and the code repos, dated items and open lessons, then reports what changed, what waits on each person, and three or four suggested next steps.

The coordinator owns the cross-cutting files (`STATUS.md`'s "Next" and "Waiting on", `TODO.md`, `DECISIONS.md`): ask it to reprioritize, record a decision that spans several workstreams, or review where things stand.
It doesn't do a workstream's work itself: it notes the work in that workstream's tasks and suggests a session for it.
That split isn't strict the other way: workstream sessions edit the project meta too, keeping their own README and `STATUS.md` row current, recording cross-cutting decisions in `DECISIONS.md`, and working across workstreams when the task calls for it.

## Work on a workstream

Start each session in the project meta with `/pm:workstream <name>` (workstream names can be fuzzy-matched).
The session syncs the project meta, runs the checks, reads the dashboard and the workstream's README, and reports the status, the last handoff and a proposed next step in a few lines.
It then waits for your go-ahead before starting anything new.
If you already know what you want to work on next, you can have the session start work immediately with `/pm:workstream <name>: <instructions>`.

While it works, it ticks tasks off and commits them, records decisions with their reasons, and lists the branches it opens in the README's `## Branches` table.

At a natural break, run `/pm:handoff`.
It brings the files up to date, makes sure nothing lives only in the conversation (uncommitted work, open questions), and says whether `/compact` or `/clear` fits next.
Compact when the next task builds on this one; clear at a milestone, then start again with `/pm:workstream <name>`.

## Other skills

| Skill             | Use it to                                                                        |
| ----------------- | -------------------------------------------------------------------------------- |
| `/pm:refresh`     | Catch a running session up after the rules or project meta changed under it.     |
| `/pm:prune`       | Run a hygiene pass: fix what the checks flag, collapse logs back into snapshots. |
| `/pm:self-review` | Review the project's own rules, skills and checks, and suggest improvements.     |
| `/pm:adopt`       | Convert an existing project ([guide](adopting.md)).                              |
| `/pm:upgrade`     | Bring the project up to a newer plugin version, from its release notes.          |

## Checks

`pm check` checks the project files (a README per workstream, a dashboard row that matches it, short handoffs, working links, and more); `pm check --facts` also checks them against the code repos on this machine.
Sessions run them at the start and at each checkpoint.
Each check can be relaxed to `info` or turned `off` in `pm.conf`: see [Configuration](configuration.md#checks).
