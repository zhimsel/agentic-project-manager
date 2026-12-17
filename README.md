# agentic-project-manager

> [!WARNING]
> **Status:** early development, not ready for use.

A project-management system for large, agent-assisted projects that span several repos and branches.
It keeps project meta (goals, status, decisions, subproject specs, handoffs) in its own git repo, apart from the code, and gives agent sessions the skills and checks to keep that meta current.

Ships as `pm`, a Claude Code plugin; this repo is also its marketplace.
The core (layout, templates, skills, checks) is tool-neutral; other agent tools will have adapters added as the need is encountered (contributions welcome!).

## License

[MIT](LICENSE)
