# agentic-project-manager

> [!WARNING]
> **Status:** early development, not ready for use.

A project-management system for large, agent-assisted projects that span several repos and branches.
It keeps project meta (goals, status, decisions, subproject specs, handoffs) in its own git repo, apart from the code, and gives agent sessions the skills and checks to keep that meta current.

Ships as `pm`, a Claude Code plugin; this repo is also its marketplace.
The core (layout, templates, skills, checks) is tool-neutral; other agent tools will have adapters added as the need is encountered (contributions welcome!).

## Install

In Claude Code (2.1.275 or later):

```text
/plugin install pm --marketplace zhimsel/agentic-project-manager
```

It needs `git` and Python 3.9+ (as `python3`), on Linux or macOS.

## Use

- New project: start Claude Code in an empty directory and run `/pm:init`.
- Existing project with its own status or decision files: run `/pm:adopt` in it.
- Each working session: `/pm:project <name>` to start, `/pm:handoff` at a break.

## Docs

- [Getting started](docs/getting-started.md): install, concepts, a first project and session.
- [Adopting an existing project](docs/adopting.md).
- [Configuration](docs/configuration.md): `pm.conf`, the checks, the CLI.
- [Design](docs/design.md): how it works and why; [spec](docs/spec.md): the requirements every change must meet.
- [Contributing](CONTRIBUTING.md).

## License

[MIT](LICENSE)
