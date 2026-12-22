# agentic-project-manager

> [!WARNING]
> **Status:** open beta (v0.x).
> Breaking changes may occur in minor releases until v1.0, so `/pm:upgrade` treats every minor release as major until then.
> Pin a version and read the release notes before upgrading.

A project-management system for large, agent-assisted projects that span several repos and branches.
It keeps project meta (goals, status, decisions, workstream specs, handoffs) in its own git repo, apart from the code, and gives agent sessions the skills and checks to keep that meta current.

Ships as `pm`, a Claude Code plugin; this repo is also its marketplace.
The core (layout, templates, skills, checks) is tool-neutral; other agent tools will have adapters added as the need is encountered (contributions welcome!).

While this plugin is intended for general/public use, it grew out of how I run my own projects; its patterns and idiomatics naturally come from my own preferences and workflows.
Contributions that make the design more configurable or more generally applicable are welcome; see [Contributing](CONTRIBUTING.md).

## How it works

Agent sessions are short-lived and forget everything between runs; however, large projects can last days/weeks/months and may span across multiple repos, branches and workstations.
This plugin bridges that gap by keeping the project's state in a separate repo of plain Markdown files, the project meta: a dashboard of every workstream and what waits on whom, the decisions made and why, and a short handoff note per workstream that says where it stands.
Each session reads only what it needs from those files (using less context), keeps them current as it works, and leaves a fresh snapshot when it stops; git holds the history, so the files stay small enough to read every time.

You drive it through a handful of skills and tools:

- "Coordinator" sessions (`/pm:coordinator`) operate across the whole project: reporting what's changed/blocked, suggesting what to do next, and managing cross-workstream coordination.
- "Workstream" sessions (`/pm:workstream <name>`) do the work in the code repos, report before starting anything new, and wait for your go-ahead between milestones.
- Checks (`pm check`) and hooks keep the files honest and accurate: they flag stale status rows, dead links, unpushed branches and claims the repos contradict, hold back a manual compaction that would lose unrecorded work, and keep sessions from clobbering each other's git operations.

## Install

See the [Getting Started](./docs/getting-started.md) guide.

Requirements/compatibility:

- A reasonably-modern version of `git`
- Python 3.9+ (as `python3` or `python` in `$PATH`)
- Linux (distro-agnostic)
- macOS (any reasonably-modern version)

## Use

- New project: start Claude Code in an empty directory and run `/pm:init`.
- Existing project with its own status or decision files: run `/pm:adopt` in it.
- Managing the project as a whole (status, priorities, what's next): `/pm:coordinator`, the main entry point.
- Working on one workstream: `/pm:workstream <name>` to start, `/pm:handoff` at a break.

## Releases

This plugin follows [Semantic Versioning](https://semver.org) strictly.
Downstream projects use solely the version bump to determine if and how urgently they need to apply changes to themselves when their plugins are upgraded.
Thus:

- **Major release (`X.y.z`):** anything that breaks a project, including any layout or config change a project must follow (e.g. a renamed directory, file, skill or `pm.conf` key; a changed rule that a project's own files contradict).
- **Minor release (`x.Y.z`):** backwards-compatible changes or additions that can generally be safely applied, or opted-in to.
- **Patch release (`x.y.Z`):** small changes that are safe to apply in any project automatically (e.g. bug fixes).

Each project records the plugin version it was last brought up to (`plugin.version` in `pm.conf`).
After a plugin update, sessions will say when the project needs `/pm:upgrade`, depending on the version bump:

- Patch releases only? It won't.
- Minor releases only? _Suggest_ it at the next natural break.
- Major releases? _Require it_ before any further project meta changes are made.

`/pm:upgrade` reads the release notes in between, proposes this project's changes, and makes them once you approve.

## Docs

- [Getting started](docs/getting-started.md): install, concepts, a first project and session.
- [Adopting an existing project](docs/adopting.md).
- [Configuration](docs/configuration.md): `pm.conf`, the checks, the CLI.
- [Releases](#releases): what each version bump may contain, and following them with `/pm:upgrade`.
- [Design](docs/design.md): how it works and why; [spec](docs/spec.md): the requirements every change must meet.
- [Contributing](CONTRIBUTING.md).

## License

[MIT](LICENSE)
