# agentic-project-manager

Rules for anyone, human or agent, working on this repo.
Design: [docs/design.md](docs/design.md).

## Principles

- **Keep it simple until complexity is needed.**
  When building or changing something, add an option, command, hook or check only when a real project needs it.
- The CLI favors compatibility first, maintainability second, capability third: Python 3.9+ standard library and `git` only, no third-party packages; Windows isn't supported.
- Skills, rules and templates use tool-neutral wording; tool-specific names live only in the adapter files.
